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
