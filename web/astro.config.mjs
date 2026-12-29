import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { defineConfig } from 'astro/config';

/** Detiene la compilacion si a un envase le falta un archivo: mejor aqui que en el celular de un cliente. */
const revisarModelos = { name: 'revisar-modelos', hooks: { 'astro:build:start': () => {
  const datos = new URL('./src/content/envases/', import.meta.url);
  const faltan = readdirSync(datos).filter((f) => f.endsWith('.json')).flatMap((f) => JSON.parse(readFileSync(new URL(f, datos), 'utf8')).colores
    .flatMap((c) => ['.glb', '.usdz', '.webp', ''].map((x) => `public/modelos/${f.slice(0, -5)}/${x ? c.id + x : `panel/${c.id}.usdz`}`)))
    .filter((r) => !existsSync(new URL(r, import.meta.url)));
  if (faltan.length) throw new Error(`Faltan archivos en web/:\n  ${faltan.join('\n  ')}\nLas imagenes .webp se crean con: npm run miniaturas\nLos de panel/ se crean con: npm run panel-ar`);
} } };

export default defineConfig({
  base: process.env.BASE ?? '/', outDir: process.env.SALIDA ?? './dist', // los cambia herramientas/paginas.mjs
  integrations: [revisarModelos],
  devToolbar: { enabled: false },
  vite: { build: { chunkSizeWarningLimit: 1200 } }, // model-viewer incluye three.js
});
