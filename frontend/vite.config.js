import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

const api = `http://127.0.0.1:${process.env.STORE_API_PORT || "8000"}`;

export default defineConfig({
  plugins: [tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: {
    host: "127.0.0.1",
    proxy: {
      "/api/chat": api,
      "/admin/catalogs": api,
      "/admin/imports": api,
      "/admin/inventory": api,
      "/admin/enrichment": api,
    },
  },
});
