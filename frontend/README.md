# Inventory and Chat Prototype

From the repository root, run `npm --prefix frontend ci`, then
`npm --prefix frontend run dev`. Open the URL shown by Vite.

From **Estoque**, browse the sample catalog by name, code, or availability.
To preview an inventory import while working in the frontend worktree, start
the local API from the backend worktree. After applying the database migrations,
run `docker compose run --rm --service-ports backend uvicorn backend.main:app --host 0.0.0.0`
there, then open **Importar planilha** in Vite and choose an `.xls` export.
Vite proxies the preview request to `127.0.0.1:8000`. The preview compares the
upload with the PostgreSQL catalog without applying stock changes.

Open **Chat** and try **Vocês têm trena de 5 m?** to see a product card with
price and availability. Answers are based on simple keyword matching against
the same sample inventory. Conversation history is kept in memory until the
page is reloaded.

To verify the frontend, run `npm --prefix frontend run check` and
`npm --prefix frontend run build`.
