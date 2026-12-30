/** Sirve la muestra de vidrio de un envase con HTTPS, que el AR exige (certificado de prueba).
 *  Uso, desde la raiz: node envases/comun/servir_muestra.mjs envase-02          solo este equipo
 *                      node envases/comun/servir_muestra.mjs envase-02 --wifi   tambien los celulares de la misma wifi
 *  --http quita el certificado: solo para revisar en este equipo, sin AR (puerto 4324).
 *  --puerto 4330 usa otro puerto si ese esta ocupado. */
import { createReadStream, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const [id, ...op] = process.argv.slice(2), web = new URL('../../web/', import.meta.url), wifi = op.includes('--wifi');
if (!/^[\w-]+$/.test(id ?? '')) throw new Error('Falta el envase, por ejemplo envase-02');
const outDir = fileURLToPath(new URL(`../${id}/export/muestra/`, import.meta.url));
if (!existsSync(outDir)) throw new Error(`No existe ${outDir}`);
const desdeWeb = createRequire(new URL('package.json', web)), desdeAstro = createRequire(desdeWeb.resolve('astro'));
const modulo = async (r, n) => import(pathToFileURL(r.resolve(n)).href);
const { preview } = await modulo(desdeAstro, 'vite'), ssl = (await modulo(desdeWeb, '@vitejs/plugin-basic-ssl')).default;
const visor = fileURLToPath(new URL('node_modules/@google/model-viewer/dist/model-viewer.min.js', web));
const s = await preview({ configFile: false, root: outDir, appType: 'mpa', build: { outDir }, preview: { host: wifi ? true : 'localhost', port: Number(op[op.indexOf('--puerto') + 1 || -1]) || (op.includes('--http') ? 4324 : 4323), strictPort: true },
  plugins: [...(op.includes('--http') ? [] : [ssl()]), { name: 'muestra', configurePreviewServer(x) { x.middlewares.use((q, r, seguir) => {
    const ruta = q.url.split('?')[0]; r.setHeader('Cache-Control', 'no-store');
    if (ruta === '/model-viewer.min.js') { r.setHeader('Content-Type', 'text/javascript'); return createReadStream(visor).pipe(r); }
    if (ruta.endsWith('.usdz')) r.setHeader('Content-Type', 'model/vnd.usdz+zip');
    seguir();
  }); } }] });
s.printUrls();
