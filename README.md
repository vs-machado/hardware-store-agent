# Hardware Store Agent

## Local Docker setup

Copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` before running Compose:

```sh
cp .env.example .env
# Set POSTGRES_PASSWORD in .env, then:
docker compose up -d --wait db
docker compose build backend
docker compose run --rm backend alembic upgrade head
```

PostgreSQL 16 uses a named volume and has no port published on the host. Other Compose services can connect to `db:5432`. The first Alembic migration enables `vector` in the application database. A downgrade leaves the extension in place because it may have been installed before Alembic. `docker compose down` stops the stack and keeps the data.

To see which migration is applied, run `docker compose run --rm backend alembic current`.

`backend/db.py` uses the PostgreSQL connection settings supplied by Compose (`PGHOST`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`, and optional `PGPORT`). Use `get_session` as a FastAPI dependency; writes through that session require an explicit commit. For worker jobs, use `with SessionFactory.begin() as session:` to commit on success or roll back on error.

The Python and Node images install dependencies from their lockfiles. Use the `backend` service for migrations, one-off checks, and the local inventory preview API. Start the web interface with Vite.

```sh
docker compose build backend frontend
docker compose run --rm backend
docker compose run --rm frontend
```

## Install dependencies

With `uv` and Python 3.10 installed, run the following from the project root:

```sh
export UV_PROJECT_ENVIRONMENT=.worktools/venv
uv sync --locked --python 3.10
uv run --locked python -c "import xlrd; print('xlrd:', xlrd.__version__)"
```

For the frontend, use Node.js 20.19 or later in the 20.x series, or Node.js 22.12 or later:

```sh
npm --prefix frontend ci
```

The resolved dependency versions are recorded in `uv.lock` and `frontend/package-lock.json`. The backend uses LlamaIndex Core and the `PGVectorStore` integration. The optional semantic worker uses local multilingual E5 embeddings and a configurable chat model. The `pgvector` Python package does not install the extension on the PostgreSQL server.

## Validate an inventory export

Place the local export in `data/imports/`, which is ignored by Git. Run this command from the project root after installing the Python dependencies:

```sh
export UV_PROJECT_ENVIRONMENT=.worktools/venv
uv run --locked python -m backend.ingestion.inventory_xls data/imports/balanco.xls
```

The command validates a single-sheet, single-store `.xls` and prints row counts without writing to the catalog. The fields retained are `procod` (internal code), `prodes` (original description), `prouni` (optional unit), `propdv` (sale price), and `qtde` (quantity). `loja` guards against mixing store exports. An optional text column named `gtin` supplies public identifiers. Zero and negative quantities are retained as unavailable; blank quantities are rejected. Confirm that the export is complete and `procod` is stable across exports before applying a snapshot.

### Audit GTIN candidates

Run `uv run --locked python -m backend.ingestion.gtin_audit data/imports/balanco.xls` to compare checksum-valid text in `procod` and `proref` locally. Add `--report .worktools/gtin-audit.json` to create a new private report in an existing directory. The comparison pads identifiers to 14 digits. Agreement does not prove assignment. The store uses `procod` for both manufacturer barcodes and internal codes. Without an explicit `gtin` column, new or unidentified products can use a checksum-valid 13-digit `procod` starting with `789` or `790` unless a valid `proref` disagrees. This conservative filter reflects the current export. It can miss other valid barcodes and cannot guarantee assignment. The worker may query inferred GTINs publicly. Never use `proref` alone as a search identifier.

Only supply the optional `gtin` column from a trusted barcode export. Keep leading zeros as text. Nonempty values must pass the GTIN-8, -12, -13 or -14 checksum. A blank cell in this column clears the stored GTIN. Without this column, an existing GTIN takes precedence on an unchanged description. A changed description triggers fresh inference. Changing the identifier invalidates enrichment and schedules active products again. Regenerate pending previews after deploying this change because the catalog digest now includes GTINs.

### Preview catalog changes

After building the backend image and applying the migrations, compare the export with `public.products`:

```sh
docker compose run --rm --user "$(id -u):$(id -g)" \
  --volume "$PWD/data/imports:/imports:ro" backend \
  python -m backend.ingestion.preview /imports/balanco.xls
```

The preview prints counts for new, updated, and missing products and for incoming rows with zero or negative stock. Stock counts can overlap with new or updated products. The command only reads the catalog.

### Preview in the browser

After applying the database migrations, start the API and Vite in separate terminals:

```sh
docker compose run --rm backend python -m backend.services.auth admin
docker compose run --rm --service-ports backend uvicorn backend.main:app --host 0.0.0.0
npm --prefix frontend run dev
```

Use the address printed by Vite and sign in with the administrator credentials. `POST /admin/imports/preview?filename=balanco.xls` accepts raw `.xls` bytes with `Content-Type: application/vnd.ms-excel` (up to 10 MiB) and returns the import ID and counts. `GET /admin/imports/{id}` returns status, and `POST /admin/imports/{id}/apply` accepts `{"confirmed": true}`. Applying the same import ID again returns its previous result. If the inventory changed since the preview, upload the file again.

The API currently uses HTTP Basic with Argon2id password hashes. Compose publishes it on loopback for local development. Use HTTPS and production authentication protections before making it remotely accessible. Stage uploads in the `inventory_uploads` volume. Run `docker compose run --rm backend python -m backend.services.inventory` periodically to remove unconfirmed uploads after 24 hours.

The app opens at “Chat”. Use an active store account and follow the [chat setup](#counter-chat-api) to enable answers from the inventory. Open “Estoque” and sign in as an administrator to browse products by name, code, GTIN or availability. Open “Enriquecimento” to inspect evidence. If port 8000 is occupied, start the backend with `docker compose run --rm -p 127.0.0.1:8100:8000 backend uvicorn backend.main:app --host 0.0.0.0` and run `STORE_API_PORT=8100 npm --prefix frontend run dev`.

`GET /admin/inventory` requires administrator HTTP Basic credentials and returns
`items` in code order with `code`, `name`, `gtin`, `price`, `quantity` and `unit`.
Price and quantity are decimal strings. An inactive product with a previously
positive quantity has zero current stock. Quantities reported as zero or negative
by the import are preserved. `snapshot_date` is the date of the most recent
applied import in São Paulo, or `null` before the first import.

## Product enrichment

### Background semantic enrichment

Apply `alembic upgrade head` before starting the updated API or either worker.
The discovery worker collects provisional evidence. The separate semantic
worker handles every active SKU after discovery reaches a terminal state
or immediately when the SKU already has reviewed knowledge. Run both for
new inventories. Prices and positive stock changes do not trigger generation.

Select one provider with `ENRICHMENT_PROVIDER`. The semantic worker is
opt-in. It never switches providers after a failure. Restart it after
changing the provider, credentials or model.

| Provider | Authentication | Model and endpoint |
| --- | --- | --- |
| `codex` (default) | ChatGPT login in the store's Codex home | Leave `ENRICHMENT_CHAT_MODEL` blank for the CLI default or set a Codex model. No key or URL is needed. |
| `openrouter` | Set `ENRICHMENT_CHAT_KEY` to the OpenRouter token | Set `ENRICHMENT_CHAT_MODEL` to the provider/model ID. The endpoint is fixed to `https://openrouter.ai/api/v1/chat/completions`. |
| `compatible` | Optional `ENRICHMENT_CHAT_KEY` | Set both `ENRICHMENT_CHAT_MODEL` and the full trusted `ENRICHMENT_CHAT_URL`. |

For HTTP providers, select a model supporting JSON object responses. The
selected provider receives product descriptions, GTINs, reviewed evidence,
reviewed synonyms and eligible candidate attributes. Keep keys out of Git.
Local E5 files are required for all three providers.

```sh
mkdir -p .worktools/e5-large
base=https://huggingface.co/Xenova/multilingual-e5-large/resolve/00fc3aeb3dbb95842de2ac1961d33c6319acf57b
curl -fL "$base/tokenizer.json" -o .worktools/e5-large/tokenizer.json
curl -fL "$base/onnx/model_quantized.onnx" -o .worktools/e5-large/model_quantized.onnx
docker compose --profile semantic build semantic
# Codex only, once per store if the session is not already available
docker compose --profile semantic run --rm --no-deps semantic codex login --device-auth
docker compose --profile semantic up -d semantic
```

Compose persists the store login in the private `codex_auth` volume.
For a host process, use the same `STORE_CODEX_HOME` as the store login
(default `~/.hardware-store/codex`). Set `CODEX_HOME` to that directory
when running the login command manually. A personal CLI session in
`~/.codex` is separate. The worker checks for ChatGPT authentication
before claiming any jobs and runs each product in an ephemeral directory.

The worker verifies both files before loading them. Each snapshot in
`product_knowledge` contains the normalized name, categories, synonyms,
applications with provenance, retrieval-only needs and a 1024-dimensional vector. Use the same E5
revision with the `query: ` prefix at retrieval time. Reviewed facts remain in
`products.enrichment`. Generation never approves a web candidate. Inspect
`knowledge_jobs` for attempts, due times and error classes. After fixing a
provider error, reset exhausted rows with
`UPDATE knowledge_jobs SET attempts=0,error=NULL,due=now() WHERE attempts=3 AND due<=now();`
To reconsider active SKUs after a model or prompt change, run
`INSERT INTO knowledge_jobs(product_id) SELECT id FROM products WHERE active ON CONFLICT DO NOTHING;`
Identical inputs skip both models.

On upgrade from E5-small, stop the previous semantic worker, apply
`alembic upgrade head`, and start the rebuilt worker. The migration queues active
products and keeps existing snapshots while their new vectors are generated.
Availability and reviewed facts still come from the inventory.

### Counter chat API

The chat uses GPT through Codex CLI by default (`CHAT_PROVIDER=codex`), with the
same isolated ChatGPT login used by semantic enrichment. The backend and worker
share the `codex_auth` volume in Compose. Sign in once using the semantic
worker command above. For local runs, the CLI uses `STORE_CODEX_HOME`, which
defaults to `~/.hardware-store/codex`. Leave `CHAT_MODEL` empty to use the
CLI default or set it to a model available to the store account.

For an OpenAI-compatible HTTP endpoint, explicitly set `CHAT_PROVIDER=compatible`,
`CHAT_URL` and `CHAT_MODEL`. Set `CHAT_KEY` when required. The model must support
structured JSON output. The backend sends questions, their bounded chat
history, and candidate descriptions with reviewed application text to this
provider. The service uses HTTP Basic credentials for active store users. Host
installations need `uv sync --group semantic` and `E5_DIR` pointing to the pinned
files. Compose mounts the same files into the backend and worker.

`POST /api/chat` retrieves up to 30 candidates per channel with BM25 and
multilingual E5-large. BM25 uses positive IDF so frequent catalog terms can
contribute a lexical match. Equal-weight RRF uses a constant of 60. The answer model
chooses up to five suitable IDs. The backend checks current price, stock and
identity again before sending cards. The backend can ask for missing information
and quotes documented applications directly from the stored evidence. During a
rebuild, vector retrieval covers indexed products and BM25 can find the remaining
active items by description. The endpoint returns HTTP 503 if no active product
has a current E5-large vector yet, or if either model is unavailable. The
snapshot date is the date of the latest applied import in São Paulo time.

The single-store feedback service accepts a sanitized dispute or synonym
for a specific identity and turn. Independent administrator review can add
or retract local search vocabulary. Technical disputes remain separate.
The chat capture and reviewer interfaces are pending.

### Manufacturer catalogs

After updating the checkout, rebuild the API, apply migration 0007 and start
the worker. Restart the API and Vite as described in [Preview in the browser](#preview-in-the-browser).

```sh
docker compose build backend
docker compose run --rm backend alembic upgrade head
docker compose up -d --build worker
```

In “Enriquecimento”, expand “Catálogos PDF · Administração” and sign in as
an administrator. Choose a PDF you have permission to process, enter “Marca”,
“Edição” and a public “URL de origem”, then select “Enviar catálogo”. The URL
is provenance only. Avoid signed links and secrets. The API never fetches it.

- `POST /admin/catalogs?brand=Atlas&edition=2025&source_url=https%3A%2F%2Fexample.org%2Fatlas.pdf`
  accepts raw `application/pdf` up to 200 MiB and returns HTTP 202. Uploading
  identical bytes for the same normalized brand returns the original record,
  including its original edition, URL and status.
- `GET /admin/catalogs` lists the last 50 uploads. Poll `GET /admin/catalogs/{id}`
  for `pending`, `ready` or `failed`. Pending includes extraction in progress.
- `GET /admin/catalogs/{id}/pages/{number}` returns untrusted native text for a
  one-based PDF page after extraction. An empty string marks a page without
  native text. The count includes blank pages. No OCR runs.

Compose stores PDFs in the shared `catalog_uploads` volume and extracted text
in PostgreSQL. Outside Compose, set `CATALOG_UPLOAD_DIR` to the same directory
for both processes. The worker reads one document per iteration in a separate
process with a 120-second timeout. Documents over 2,000 pages, 500,000 characters
per page or 25 million characters total fail without publishing partial pages.
Keep the database and volume together when backing up or restoring.

Catalog ingestion does not yet associate pages with inventory or change chat
answers. The product analysis section reads discovery status from the API. The
[enrichment plan](docs/enrichment-plan.md) covers matching, fallback sources
and the 254-product pilot.

## Enrichment worker

After `alembic upgrade head`, run `docker compose up -d --build worker`.
Migration 0005 queues existing active pending products. PostgreSQL triggers keep
one job per product in the inventory transaction. Identity changes replace the
job; deactivation removes it. Price and positive stock changes preserve work.

Workers poll every three seconds, reclaim expired 60-second leases and allow
three attempts. Inspect progress with `SELECT status, count(*) FROM enrichment_jobs GROUP BY status;`.
Stop existing workers before migration 0006, which requeues query-only jobs.
Compose starts a private SearXNG service with JSON search enabled. Workers send
a valid GTIN first and fall back to the original description. Search queries
request exclusion of Mercado Livre. The worker also filters excluded domains
before counting candidates and checks every redirect before connecting.

Migration 0008 adds `enrichment_jobs.search_results`. Each completed attempt
replaces the list with up to five distinct URLs in search order, including
titles and snippets, even when no page qualifies. These unverified hits may
include PDFs and pages the worker never visited. They are separate from the
selected candidate and never serve as product evidence.

The worker fetches public HTML and uses offline Chromium and Crawl4AI to
extract Markdown. Web discovery skips PDF links and does not render JavaScript. Each attempt fetches at most three distinct
URLs. The worker discards identity mismatches and prefers confirmed matches over
uncertain ones. A `ready` job holds one `candidate` with the source URL, title,
Markdown, identity verdict, provisional attributes and conflicting field names.
Markdown attributes retain their source lines. Ambiguous measurements are omitted.
Before removing scripts, the crawler reads inline JSON-LD without executing it or
resolving external contexts. It examines Product nodes at the root, in graphs
and in explicit ProductGroup variants. When an expected GTIN is available,
a unique matching node with compatible product text can provide brand, model,
material and color. Structured evidence is stored as normalized JSON lines in
the candidate Markdown field. Do not mix these fields with siblings, offers or
unscoped page text. Without usable structured identifiers, Markdown rules apply.
For an explicit match in a two-column barcode table or adjacent barcode/measurement
rows, only the matched table or row is kept as evidence. Variant rows support
voltage, power and volume. Ambiguous multi-code pages provide no attributes.
A confirmed match is a rule-based decision and still requires review.
The candidate stays on the job for review; product knowledge remains pending.
Treat all candidate text as untrusted data.

## Enrichment dashboard API

`GET /admin/enrichment` requires administrator HTTP Basic credentials. It returns
all active products in internal code order as `items` and a `counts` object with
one total per status, including zeros. Each item has a string `code`, the original
description as `name`, a `status`, and nullable `source`, `excerpt` and `error` fields.

- `pending` includes queued jobs, automatic retries and work in progress.
- `failed` indicates terminal failure. The job error is a diagnostic code.
- `candidate` indicates an inconclusive match.
- `confirmed` indicates a confirmed identity or an already enriched product.
  Identity confirmation alone does not approve extracted attributes.

Ready jobs include the source URL and up to 300 characters of untrusted
evidence. Render excerpts as plain text. Reading this endpoint leaves jobs unchanged.

## Lint and format

After installing the Python and frontend dependencies, enable the Git hook once per clone:

```sh
export UV_PROJECT_ENVIRONMENT=.worktools/venv
uv run --locked pre-commit install
```

The hook checks only staged files that match Ruff or Biome. It reports issues without rewriting files or running application tests. Fix any issues and stage the fixes before retrying the commit.

To check the entire project from the root:

```sh
export UV_PROJECT_ENVIRONMENT=.worktools/venv
uv run --locked ruff check .
uv run --locked ruff format --check .
npm --prefix frontend run check
```

The frontend check runs Biome's lint, formatting, and import organization checks together. Use `npm --prefix frontend run lint` for lint only. Both commands fail on warnings. To apply formatting, run `uv run --locked ruff format .` for Python or `npm --prefix frontend run format` for the frontend.

## Continuous integration

GitHub Actions runs Ruff and Biome in parallel on every push and pull request. The CI jobs check the full project rather than only staged files.

Backend tests run on pull requests and pushes to the default branch. Run them locally with `uv run --locked python -m pytest` after setting `UV_PROJECT_ENVIRONMENT` as above. Tests generate synthetic `.xls` files. To also run the transaction tests locally, set `TEST_POSTGRES_DSN` to a disposable PostgreSQL database with the Alembic migrations applied. CI starts and migrates that database automatically.
