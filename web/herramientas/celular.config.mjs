/** npm run celular: sirve la version compilada en la wifi con HTTPS, que la camara exige.
 *  Escribe en esta consola que pasa con la camara y el AR de cada celular. Ese registro no va en la version publicada. */
import { existsSync, readFileSync } from 'node:fs';
import basicSsl from '@vitejs/plugin-basic-ssl';

const registro = `<script>(() => {
  const enviar = (que, mas = {}) => fetch('/registro', { method: 'POST', keepalive: true, body: JSON.stringify({ que, ...mas }) }).catch(() => {});
  const md = navigator.mediaDevices, original = md?.getUserMedia?.bind(md);
  const permiso = async () => { try { return (await navigator.permissions.query({ name: 'camera' })).state; } catch { return 'desconocido'; } };
  if (original) md.getUserMedia = async (c) => {
    const t = Date.now(), antes = await permiso(); enviar('pide camara', { antes });
    try { const s = await original(c); enviar('camara OK', { ms: Date.now() - t }); return s; }
    catch (e) { enviar('camara FALLA', { error: e.name, detalle: e.message, ms: Date.now() - t, antes, despues: await permiso(), oculta: document.hidden }); throw e; }
  };
  const xr = navigator.xr, sesion = xr?.requestSession?.bind(xr);
  if (sesion) xr.requestSession = async (...a) => {
    const t = Date.now(), activo = navigator.userActivation?.isActive;
    try { const s = await sesion(...a); enviar('AR inicia', { ms: Date.now() - t }); s.addEventListener('end', () => enviar('AR termina', { ms: Date.now() - t })); return s; }
    catch (e) { enviar('AR FALLA', { error: e.name, detalle: e.message, ms: Date.now() - t, activo }); throw e; }
  };
  for (const n of ['warn', 'error']) { const o = console[n]; console[n] = (...a) => { enviar('consola ' + n, { detalle: a.map((x) => x?.stack ?? String(x)).join(' ').slice(0, 600) }); o.apply(console, a); }; }
  addEventListener('error', (e) => enviar('error', { detalle: e.message }));
  addEventListener('unhandledrejection', (e) => enviar('error', { detalle: String(e.reason) }));
  addEventListener('load', async () => {
    const v = document.querySelector('#visor');
    v.addEventListener('ar-status', (e) => enviar('AR', { estado: e.detail.status }));
    v.addEventListener('ar-ancla', (e) => enviar('ancla', e.detail));
    // Solo en esta prueba: distancia que el telefono cree tener al envase, para compararla con un metro.
    const metro = document.createElement('p'); metro.style.cssText = 'margin:0;text-align:center;font-size:20px'; let anotado = 0;
    v.addEventListener('ar-status', (e) => { if (e.detail.status === 'session-started') document.querySelector('.tarjeta').append(metro); else if (e.detail.status === 'not-presenting') metro.remove(); });
    v.addEventListener('ar-distancia', ({ detail: d }) => {
      metro.textContent = 'Distancia al envase: ' + Math.round(d.metros * 100) + ' cm';
      if (Date.now() - anotado > 3000) { anotado = Date.now(); enviar('distancia', { cm: Math.round(d.metros * 100), adivina: d.adivina }); }
    });
    let escala = 0; v.addEventListener('ar-escala', (e) => { clearTimeout(escala); escala = setTimeout(() => enviar('tamano', { porcentaje: e.detail }), 500); });
    document.querySelector('#verar').addEventListener('click', () => enviar('toca Ver en mi espacio', { puede: v.canActivateAR }));
    document.querySelector('#usar-camara').addEventListener('click', () => enviar('toca Camara'));
    enviar('abre', { seguro: isSecureContext, camara: !!original, permiso: await permiso(), boton: !document.querySelector('#usar-camara').hidden, webxr: await (navigator.xr?.isSessionSupported('immersive-ar').catch(() => 'error') ?? 'no existe') });
  });
})()</script>`;

const servidorDePrueba = { name: 'servidor-de-prueba', configurePreviewServer(servidor) {
  servidor.middlewares.use((q, r, seguir) => {
    const ruta = q.url.split('?')[0];
    if (ruta === '/registro' && q.method === 'POST') {
      let t = ''; q.on('data', (d) => { if (t.length < 4000) t += d; });
      q.on('end', () => { console.log(new Date().toLocaleTimeString('es'), t.replace(/[^\x20-\x7e\u00a0-\uffff]/g, ''), '|', q.headers['user-agent']); r.writeHead(204).end(); });
      return;
    }
    if (ruta.endsWith('.usdz')) r.setHeader('Content-Type', 'model/vnd.usdz+zip'); // el AR de iPhone lo pide
    const id = ruta.match(/^\/((?:envase|ar)\/[\w-]+)\/?$/)?.[1]; // tambien la entrada de los QR
    const pagina = new URL(id ? `../dist/${id}/index.html` : '../dist/index.html', import.meta.url);
    if ((!id && ruta !== '/') || !existsSync(pagina)) return seguir();
    r.setHeader('Content-Type', 'text/html; charset=utf-8'); r.setHeader('Cache-Control', 'no-store');
    r.end(readFileSync(pagina, 'utf8').replace('</head>', `${registro}</head>`));
  });
} };

export default { appType: 'mpa', plugins: [basicSsl(), servidorDePrueba], preview: { host: true, port: 4322, strictPort: true } };
