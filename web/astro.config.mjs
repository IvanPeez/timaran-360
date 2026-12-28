import { defineConfig } from 'astro/config';

export default defineConfig({
  devToolbar: { enabled: false },
  vite: { build: { chunkSizeWarningLimit: 1200 } }, // model-viewer incluye three.js
});
