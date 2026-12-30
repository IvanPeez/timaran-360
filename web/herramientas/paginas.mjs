/** npm run paginas: compila para GitHub Pages en web/dist-paginas.
 *  npm run paginas -- --publicar: ademas la sube a la rama gh-pages del repositorio indicado en DESTINO (por defecto, origin).
 *  Solo sube la version compilada, nunca el codigo ni los archivos de Blender. */
import { execFileSync, execSync } from 'node:child_process';
import { rmSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const web = fileURLToPath(new URL('..', import.meta.url)), salida = fileURLToPath(new URL('../dist-paginas/', import.meta.url));
const destino = process.env.DESTINO ?? execSync('git remote get-url origin', { cwd: web, encoding: 'utf8' }).trim();
const repositorio = destino.match(/([^/]+?)(\.git)?$/)[1], dueno = destino.split('/').at(-2);
rmSync(salida, { recursive: true, force: true });
execSync('npm run build', { cwd: web, stdio: 'inherit', env: { ...process.env, BASE: `/${repositorio}/`, SALIDA: './dist-paginas' } });
writeFileSync(`${salida}.nojekyll`, ''); // sin esto GitHub omite la carpeta _astro
writeFileSync(`${salida}vercel.json`, '{ "git": { "deploymentEnabled": false } }'); // esta rama es de GitHub: Vercel no la publica
if (process.argv.includes('--publicar')) {
  const git = (...a) => execFileSync('git', ['-c', 'core.autocrlf=false', '-c', `user.name=${dueno}`, '-c', `user.email=${dueno}@users.noreply.github.com`, ...a], { cwd: salida, stdio: 'inherit' });
  git('init', '-q', '-b', 'gh-pages'); git('add', '-A'); git('commit', '-q', '-m', 'Version compilada');
  git('push', '-q', '--force', destino, 'gh-pages'); // la rama solo guarda la ultima version compilada
  console.log(`Publicado en la rama gh-pages: https://${dueno.toLowerCase()}.github.io/${repositorio}/`);
}
