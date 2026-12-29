/** Crea la imagen de cada color (web/public/modelos/<id>/<color>.webp) con el mismo visor de la pagina.
 *  Sirve de miniatura en el selector, de portada mientras carga el 3D y de respaldo si el 3D falla.
 *  Tambien guarda en src/datos/encuadre.json la proporcion con que el visor encuadra cada envase.
 *  Uso, desde web/:  npm run miniaturas            solo las que faltan o son mas viejas que su modelo
 *                    npm run miniaturas -- --todas
 *  Usa el Chrome o Edge ya instalado; en otro equipo se puede indicar con la variable CHROME. */
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { camaraDe } from '../src/datos/encuadrar.js';

const WEB = fileURLToPath(new URL('..', import.meta.url));
const MODELOS = join(WEB, 'public/modelos'), DATOS = join(WEB, 'src/content/envases');
const LADO = 800; // px. La altura de la imagen es la del visor: portada y 3D coinciden.
const todas = process.argv.includes('--todas');

const ENCUADRE = join(WEB, 'src/datos/encuadre.json');
const encuadre = existsSync(ENCUADRE) ? JSON.parse(readFileSync(ENCUADRE, 'utf8')) : {};
const pendientes = [];
for (const f of readdirSync(DATOS).filter((n) => n.endsWith('.json'))) {
  const id = f.slice(0, -5);
  const { colores, medidas_mm } = JSON.parse(readFileSync(join(DATOS, f), 'utf8'));
  for (const { id: color, exposicion = 1 } of colores) {
    const glb = join(MODELOS, id, `${color}.glb`), webp = join(MODELOS, id, `${color}.webp`);
    if (!existsSync(glb)) { console.error(`FALTA ${id}/${color}.glb`); process.exitCode = 1; continue; }
    if (todas || !encuadre[id] || !existsSync(webp) || statSync(webp).mtimeMs < statSync(glb).mtimeMs) pendientes.push({ id, ruta: `${id}/${color}`, webp, alto: medidas_mm.alto, exposicion });
  }
}
if (!pendientes.length) { console.log('Las miniaturas estan al dia.'); process.exit(); }

const chrome = [process.env.CHROME, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].find((r) => r && existsSync(r));
if (!chrome) { console.error('No encontre Chrome ni Edge. Indica la ruta en la variable CHROME.'); process.exit(1); }

// La camara sale de datos/camara.json, la misma que usa la pagina, ajustada a la altura de cada envase.
const camara = JSON.parse(readFileSync(join(WEB, 'src/datos/camara.json'), 'utf8'));
const pagina = `<!doctype html><style>body{margin:0}model-viewer{display:block;width:${LADO}px;height:${LADO}px;background:transparent;--poster-color:transparent;--progress-bar-color:transparent}</style>
<script type="module" src="/visor.js"></script>
<model-viewer id="v" camera-orbit="${camara.entrada}" camera-target="${camara.objetivo}" field-of-view="${camara.campo}" min-camera-orbit="${camara.minimo}" max-camera-orbit="${camara.maximo}" shadow-intensity="${camara.sombra}" shadow-softness="${camara.suavidad}" interaction-prompt="none"></model-viewer>
<script>
  const v = document.querySelector('#v');
  window.tomar = (ruta, c, exposicion) => new Promise((si, no) => {
    v.addEventListener('error', () => no(new Error('no cargo ' + ruta)), { once: true });
    v.addEventListener('load', async () => {
      v.jumpCameraToGoal(); await new Promise((r) => setTimeout(r, 500));
      const ideal = await createImageBitmap(await v.toBlob({ idealAspect: true })); // solo interesa su proporcion
      si({ imagen: v.toDataURL('image/webp', .74), proporcion: ideal.width / ideal.height });
    }, { once: true });
    v.minCameraOrbit = c.minimo; v.maxCameraOrbit = c.maximo; v.cameraTarget = c.objetivo; v.cameraOrbit = c.entrada; v.exposure = exposicion;
    v.src = '/modelos/' + ruta + '.glb';
  });
</script>`;
const servidor = createServer((q, r) => {
  const p = decodeURIComponent(new URL(q.url, 'http://x').pathname);
  if (p === '/') { r.writeHead(200, { 'content-type': 'text/html' }); return r.end(pagina); }
  const archivo = p === '/visor.js' ? join(WEB, 'node_modules/@google/model-viewer/dist/model-viewer.min.js') : p.startsWith('/modelos/') && !p.includes('..') ? join(MODELOS, p.slice(9)) : '';
  if (!archivo || !existsSync(archivo)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': p.endsWith('.js') ? 'text/javascript' : 'model/gltf-binary' }); r.end(readFileSync(archivo));
}).listen(0, '127.0.0.1');
await new Promise((r) => servidor.once('listening', r));

const perfil = mkdtempSync(join(tmpdir(), 'miniaturas-'));
const proceso = spawn(chrome, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${perfil}`, '--no-first-run', '--ignore-gpu-blocklist', '--force-device-scale-factor=1', `--window-size=${LADO},${LADO}`, `http://127.0.0.1:${servidor.address().port}/`], { stdio: ['ignore', 'ignore', 'pipe'] });
try {
  const puerto = await new Promise((si, no) => { let t = ''; setTimeout(() => no(new Error('el navegador no respondio')), 20000).unref(); proceso.stderr.on('data', (d) => { const m = (t += d).match(/ws:\/\/[^:]+:(\d+)/); if (m) si(m[1]); }); });
  let hoja;
  for (let i = 0; i < 50 && !hoja; i++) { hoja = (await (await fetch(`http://127.0.0.1:${puerto}/json`)).json()).find((x) => x.type === 'page' && x.url.startsWith('http')); if (!hoja) await new Promise((r) => setTimeout(r, 100)); }
  const ws = new WebSocket(hoja.webSocketDebuggerUrl); await new Promise((r) => { ws.onopen = r; });
  let n = 0;
  const evaluar = (expression) => new Promise((si, no) => {
    const id = ++n;
    const oir = (m) => { const d = JSON.parse(m.data); if (d.id !== id) return; ws.removeEventListener('message', oir); const falla = d.error?.message ?? d.result.exceptionDetails?.exception.description; falla ? no(new Error(falla)) : si(d.result.result.value); };
    ws.addEventListener('message', oir);
    ws.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression, awaitPromise: true, returnByValue: true } }));
  });
  for (let i = 0; i < 100; i++) { // hasta que la pagina y el visor esten listos
    if (await evaluar(`document.readyState === 'complete' && !!customElements.get('model-viewer') && !!window.tomar`).catch(() => false)) break;
    await new Promise((r) => setTimeout(r, 100));
  }
  for (const { id, ruta, webp, alto, exposicion } of pendientes) {
    const { imagen, proporcion } = await evaluar(`tomar(${JSON.stringify(ruta)}, ${JSON.stringify(camaraDe(camara, alto))}, ${exposicion})`);
    const datos = Buffer.from(imagen.split(',')[1], 'base64');
    encuadre[id] = +proporcion.toFixed(3);
    writeFileSync(webp, datos); console.log('OK', `${ruta}.webp`, Math.round(datos.length / 1000), 'KB');
  }
  ws.close();
  writeFileSync(ENCUADRE, JSON.stringify(encuadre, null, 1) + '\n'); console.log('OK encuadre', JSON.stringify(encuadre));
} finally {
  proceso.kill(); servidor.close(); servidor.closeAllConnections();
  await new Promise((r) => setTimeout(r, 500));
  try { rmSync(perfil, { recursive: true, force: true }); } catch { /* el sistema limpia la carpeta temporal */ }
}
process.exit();
