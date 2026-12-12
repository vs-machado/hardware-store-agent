# Inventory and Chat Prototype

From the repository root, run `npm --prefix frontend ci`, then
`npm --prefix frontend run dev`. Open the URL shown by Vite.

From **Estoque**, browse the sample catalog by name, code, or availability.
Follow the [project setup](../README.md#preview-in-the-browser) to apply the
migrations, create an administrator, and start the local API. Open **Importar
planilha** in Vite and choose an `.xls` export. Review the preview and select
**Aplicar estoque** only after confirming that the export is complete.
Vite proxies inventory requests to `127.0.0.1:8000`.

Open **Chat** and try **Vocês têm trena de 5 m?** to see a product card with
price and availability. Answers are based on simple keyword matching against
the same sample inventory. Conversation history is kept in memory until the
page is reloaded.

To verify the frontend, run `npm --prefix frontend run check` and
`npm --prefix frontend run build`.

## Frontend structure

`src/main.jsx` mounts React. `src/app/` owns the header and hash navigation.
It keeps chat history in memory across page changes and unmounts the import
page when you leave it.

The frontend uses vertical slices. Keep the page, components, hooks, and data
access for a feature together in its directory under `src/features/`:

- `catalog/`: product table, search, availability filters, and sorting.
- `chat/`: conversation history, messages, composer, and demo search.
- `inventory-import/`: administrator access, workbook selection, review,
  confirmation, and requests to the inventory API.

The app imports each slice through its page. A slice can import its own files
and `src/shared/`, but should not reach into another slice. Move code into
`shared/` only when multiple slices need it, as with product visuals, sample
inventory, and formatting helpers.

Use Tailwind utilities in JSX. Keep shared design tokens, base styles and
common control styles in `src/styles.css`.

## Browser checks

From `frontend/`, run `npx playwright install chromium` once, then
`npm run test:e2e`. To use an existing Chromium installation, set
`CHROMIUM_PATH` to its executable instead. The suite starts its own Vite server
on loopback port 5198 after a production build. It exercises desktop and mobile
layouts with demo data and intercepts inventory requests with synthetic responses.
See [counter chat evaluation](../docs/chat-evaluation.md) for the first round
of questions and expected outcomes.
