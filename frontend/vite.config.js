import { defineConfig } from "vite";

export default defineConfig({
  server: {
    host: "127.0.0.1",
    proxy: {
      "/admin/imports": "http://127.0.0.1:8000",
    },
  },
});
