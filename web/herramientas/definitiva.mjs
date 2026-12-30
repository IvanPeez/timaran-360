/** npm run definitiva: compila la app para www.timaran.co/360/ en web/dist-definitiva.
 *  npm run definitiva -- --publicar: ademas la sube a la rama `vercel`, que el proyecto timaran-360 de Vercel publica solo.
 *  La web de timaran.co solo le pasa las direcciones que empiezan por /360/. */
import { execFileSync, execSync } from 'node:child_process';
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
if (process.argv.includes('--publicar')) {
  const destino = execSync('git remote get-url origin', { cwd: web, encoding: 'utf8' }).trim(), dueno = destino.split('/').at(-2);
  const correo = execSync('git log -1 --format=%ae origin/main', { cwd: web, encoding: 'utf8' }).trim(); // el mismo autor de main: Vercel solo publica a miembros del equipo
  const git = (...a) => execFileSync('git', ['-c', 'core.autocrlf=false', '-c', `user.name=${dueno}`, '-c', `user.email=${correo}`, ...a], { cwd: salida, stdio: 'inherit' });
  git('init', '-q', '-b', 'vercel'); git('add', '-A'); git('commit', '-q', '-m', 'Version compilada para www.timaran.co/360');
  git('push', '-q', '--force', destino, 'vercel'); // la rama solo guarda la ultima version compilada
  console.log('Subida a la rama vercel');
}
console.log(salida);
