import path from "path"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"
import { inspectAttr } from 'kimi-plugin-inspect-react'

// https://vite.dev/config/
export default defineConfig({
  base: './',
  build: {
    // OneDrive may briefly lock dist/assets on Windows; overwrite instead of deleting the directory.
    emptyOutDir: false,
  },
  plugins: [inspectAttr(), react()],
  server: {
    port: 3000,
    watch: {
      ignored: ['**/verification/**'],
    },
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
});
