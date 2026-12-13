import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: {
    host: "127.0.0.1",
    proxy: {
      "/admin/catalogs": "http://127.0.0.1:8000",
      "/admin/imports": "http://127.0.0.1:8000",
      "/admin/enrichment": "http://127.0.0.1:8000",
    },
  },
});
