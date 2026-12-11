# ÉFácil Ferragista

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

The resolved dependency versions are recorded in `uv.lock` and `frontend/package-lock.json`. The backend uses LlamaIndex Core and the `PGVectorStore` integration. The embedding and generation models have not yet been selected. The `pgvector` Python package does not install the extension on the PostgreSQL server.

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

Add test jobs alongside the features they cover. Fast tests should run on pull requests and pushes to the default branch. Longer end-to-end checks and checks against real external services can run on a schedule or manually.
