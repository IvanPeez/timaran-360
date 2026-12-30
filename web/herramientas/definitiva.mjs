/** npm run definitiva: compila la app para www.timaran.co/360/ en web/dist-definitiva. No publica nada.
 *  Se sube como proyecto aparte de Vercel; la web de timaran.co solo le pasa las direcciones que empiezan por /360/. */
import { execSync } from 'node:child_process';
import { copyFileSync, rmSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const RUTA = '360', INICIO = 'https://www.timaran.co/';
const web = fileURLToPath(new URL('..', import.meta.url)), salida = fileURLToPath(new URL('../dist-definitiva/', import.meta.url));
rmSync(salida, { recursive: true, force: true });
execSync('npm run build', { cwd: web, stdio: 'inherit', env: { ...process.env, BASE: `/${RUTA}/`, SALIDA: `./dist-definitiva/${RUTA}` } });
copyFileSync(`${salida}${RUTA}/404.html`, `${salida}404.html`); // Vercel la busca en la raiz

const cabecera = (source, key, value) => ({ source, headers: [{ key, value }] });
writeFileSync(`${salida}vercel.json`, JSON.stringify({
  $schema: 'https://openapi.vercel.sh/vercel.json',
  trailingSlash: true,
  redirects: ['/', `/${RUTA}`, `/${RUTA}/`].map((source) => ({ source, destination: INICIO, permanent: false })), // sin referencia no hay envase que mostrar
  headers: [
    cabecera('/(.*)', 'X-Robots-Tag', 'noindex'), // se llega con el QR, no desde un buscador
    cabecera(`/${RUTA}/_astro/(.*)`, 'Cache-Control', 'public, max-age=31536000, immutable'),
    cabecera(`/${RUTA}/modelos/(.*)`, 'Cache-Control', 'public, max-age=3600, stale-while-revalidate=86400'),
    cabecera('/(.*).usdz', 'Content-Type', 'model/vnd.usdz+zip'), // iPhone lo exige para abrir el AR
  ],
}, null, 2));
console.log(salida);
