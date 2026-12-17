# Inventory and Chat Prototype

From the repository root, run `npm --prefix frontend ci`, then
`npm --prefix frontend run dev`. Open the URL shown by Vite.

With the live inventory integration, sign in to **“Estoque”** as an administrator to browse the database by name,
code, GTIN, synonym or availability. Select a product to inspect documented
uses, evidence links and unconfirmed suggestions.
Follow the [project setup](../README.md#preview-in-the-browser) to apply the
migrations, create an administrator, and start the local API. Open **“Importar
planilha”** in Vite and choose an `.xls` export. Review the preview and select
**“Aplicar estoque”** only after confirming that the export is complete.
Open **“Enriquecimento”** and sign in as an administrator to inspect product
status, evidence, and failures. Vite proxies chat and admin requests to
`127.0.0.1:8000` by default. Set `STORE_API_PORT` to override the backend port.

Open **“Chat”**, ask about a product in the imported inventory, and sign in with
a seller or administrator account when prompted. The chat shows available
products with their prices and the date of the latest applied inventory import
when available. Credentials and conversation history are kept in memory until the page is
reloaded. See the [chat API contract](../docs/chat-api.md).

To verify the frontend, run `npm --prefix frontend run check` and
`npm --prefix frontend run build`.

## Frontend structure

`src/main.jsx` mounts React. `src/app/` owns the header and hash navigation.
It keeps chat history in memory across page changes and unmounts the import
page when you leave it.

The frontend uses vertical slices. Keep the page, components, hooks, and data
access for a feature together in its directory under `src/features/`:

- `catalog/`: product table, search, availability filters, and sorting.
- `enrichment/` displays progress, evidence, and failures from the enrichment API.
- `chat/`: conversation history, messages, composer, and chat API client.
- `inventory-import/`: administrator access, workbook selection, review,
  confirmation, and requests to the inventory API.

The app imports each slice through its page. A slice can import its own files
and `src/shared/`, but should not reach into another slice. Move code into
`shared/` only when multiple slices need it, as with product visuals, sample
inventory, and formatting helpers.

## UI components

The shadcn/ui CLI installed the New York Radix components as JavaScript
in `src/components/ui/`. See `components.json` for the registry configuration
and `src/styles.css` for the store theme. The catalog combines the shadcn/ui
Table with TanStack Table for sorting and column visibility.

From `frontend/`, add components with `npx shadcn@4.24.1 add <name>`.
Review changes before replacing generated files. Local adjustments include
Portuguese accessibility labels, a sidebar that keeps its state in memory,
a visible mobile close button, and the accessible progress value.
The shadcn/ui license is included in `public/shadcn-LICENSE.txt`.

## Browser checks

From `frontend/`, run `npx playwright install chromium` once, then
`npm run test:e2e`. To use an existing Chromium installation, set
`CHROMIUM_PATH` to its executable instead. The suite starts its own Vite server
on loopback port 5198 after a production build. It exercises desktop and mobile
layouts with sample data and intercepts chat and admin requests with synthetic
responses.
See [counter chat evaluation](../docs/chat-evaluation.md) for the first round
of questions and expected outcomes.
