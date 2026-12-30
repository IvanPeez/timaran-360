/** "Fijar aqui" en el modo camara: el envase se queda en su punto al girar el celular.
 *  El giroscopio dice cuanto giro; la textura de la mesa (rastro.ts) corrige el pulso de la mano y los pasos cortos.
 *  Siempre se ve la misma cara: para caminar alrededor hace falta el AR del sistema ("Ver en mi espacio"). */
import { crearRastro, type Punto } from './rastro';

type V3 = [number, number, number];
type M3 = [V3, V3, V3];
const RAD = Math.PI / 180;
const RETRASO = 70; // ms que tarda el video en llegar a la pantalla, si el navegador no lo informa
const VISTA = 62; // grados que abarca el lado largo del video en un celular comun

/** Giro del equipo respecto al mundo, segun la norma de deviceorientation (Z-X'-Y''). */
function giro({ alpha, beta, gamma }: DeviceOrientationEvent): M3 {
  const [a, b, g] = [alpha ?? 0, beta ?? 0, gamma ?? 0].map((q) => q * RAD);
  const ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), cg = Math.cos(g), sg = Math.sin(g);
  return [
    [ca * cg - sa * sb * sg, -sa * cb, ca * sg + sa * sb * cg],
    [sa * cg + ca * sb * sg, ca * cb, sa * sg - ca * sb * cg],
    [-cb * sg, sb, cb * cg],
  ];
}
const alMundo = (m: M3, v: V3) => m.map((f) => f[0] * v[0] + f[1] * v[1] + f[2] * v[2]) as V3;
const alEquipo = (m: M3, v: V3) => [0, 1, 2].map((i) => m[0][i] * v[0] + m[1][i] * v[1] + m[2][i] * v[2]) as V3;

/** Distancia focal del video en pixeles de pantalla: cuanto mide en pantalla algo visto a cierta distancia. */
export function focal(video: HTMLVideoElement) {
  const w = video.clientWidth, h = video.clientHeight, vw = video.videoWidth || w, vh = video.videoHeight || h;
  return Math.max(vw, vh) * Math.max(w / vw, h / vh) / 2 / Math.tan(VISTA / 2 * RAD); // object-fit: cover
}

export function iniciarFijar(app: HTMLElement) {
  const boton = app.querySelector<HTMLButtonElement>('#fijar')!, objeto = app.querySelector<HTMLElement>('#objeto')!;
  const video = app.querySelector<HTMLVideoElement>('#camara')!, guia = app.querySelector<HTMLElement>('#guia-fijar')!;
  const LIBRE = guia.textContent!;
  const rastro = crearRastro<V3>(video), conCuadros = 'requestVideoFrameCallback' in HTMLVideoElement.prototype;
  let activo = false, turno = 0, cuadro = 0, reloj = 0;
  let lecturas: { t: number; m: M3 }[] = [];
  let ancla: { punto: V3; arriba: V3; x: number; y: number; f: number } | null = null;
  let vista = { x: 0, y: 0, r: 0, e: 1 };
  // Lo que la imagen corrige al giroscopio: lo acumulado hasta la referencia, y lo medido desde ella.
  let base = { x: 0, y: 0, e: 1 }, desde = { x: 0, y: 0, e: 0 }, giroBase: M3 | null = null, perdidos = 0;

  // La pantalla acostada gira sus ejes respecto a los del equipo.
  const pantalla = (v: V3, sentido: 1 | -1): V3 => {
    const a = (screen.orientation?.angle ?? 0) * RAD * sentido, c = Math.cos(a), s = Math.sin(a);
    return [c * v[0] + s * v[1], -s * v[0] + c * v[1], v[2]];
  };
  const leer = (e: DeviceOrientationEvent) => { if (e.beta === null) return;
    lecturas.push({ t: performance.now(), m: giro(e) });
    if (lecturas.length > 40) lecturas.shift();
  };
  /** El giro que tenia el equipo cuando se tomo el cuadro que esta en pantalla. */
  const giroEn = (t: number) => lecturas.reduce((a, b) => (Math.abs(b.t - t) < Math.abs(a.t - t) ? b : a)).m;

  function anclar(m: M3) {
    const caja = objeto.getBoundingClientRect(), w = video.clientWidth, h = video.clientHeight;
    const f = focal(video);
    const x = caja.left + caja.width / 2 - w / 2, y = caja.top + caja.height / 2 - h / 2;
    ancla = { x, y, f, punto: alMundo(m, pantalla([x, -y, -f], -1)), arriba: alMundo(m, pantalla([0, f / 10, 0], -1)) };
    vista = { x: 0, y: 0, r: 0, e: 1 };
    base = { x: 0, y: 0, e: 1 }; desde = { x: 0, y: 0, e: 0 }; giroBase = null; perdidos = 0;
  }
  /** Donde cae en pantalla una direccion del mundo, medido desde el centro. */
  function caer(m: M3, v: V3): Punto | null {
    const p = pantalla(alEquipo(m, v), 1), n = Math.hypot(...v), { f } = ancla!;
    return p[2] < -n * .2 ? { x: f * p[0] / -p[2], y: -f * p[1] / -p[2] } : null;
  }
  /** Corrige con la imagen el punto que calculo el giroscopio. */
  function corregir(m: M3, g: Punto) {
    const w = video.clientWidth, h = video.clientHeight, { f } = ancla!;
    const aqui = { x: g.x + base.x + desde.x, y: g.y + base.y + desde.y };
    if (!video.videoWidth || Math.abs(aqui.x) > w / 2 || Math.abs(aqui.y) > h / 2) { cerrarTramo(); return; } // fuera de la vista: solo giroscopio
    rastro.capturar(w, h);
    const centro = { x: g.x + base.x, y: g.y + base.y };
    if (giroBase && rastro.hay()) {
      const r = rastro.medir(centro, (d) => caer(m, d), desde);
      if (r) { desde = { x: r.x, y: r.y, e: r.e }; perdidos = 0; } else perdidos++;
      const giros = Math.acos(Math.min(1, (m[0][0] * giroBase[0][0] + m[1][0] * giroBase[1][0] + m[2][0] * giroBase[2][0]
        + m[0][1] * giroBase[0][1] + m[1][1] * giroBase[1][1] + m[2][1] * giroBase[2][1]
        + m[0][2] * giroBase[0][2] + m[1][2] * giroBase[1][2] + m[2][2] * giroBase[2][2] - 1) / 2)) / RAD;
      // Cambiar de referencia suma un error pequeno: solo cuando la imagen ya se parece poco a la anterior.
      const sigue = r ? r.seguros > .5 && giros < 8 && Math.abs(r.e) < .12 && Math.hypot(r.x, r.y) < w * .2 : perdidos < 6;
      if (sigue) return;
    }
    cerrarTramo(); giroBase = m;
    rastro.referencia({ x: g.x + base.x, y: g.y + base.y }, (q) => alMundo(m, pantalla([q.x, -q.y, -f], -1)));
  }
  function cerrarTramo() {
    base = { x: base.x + desde.x, y: base.y + desde.y, e: Math.min(2.5, Math.max(.4, base.e * (1 + desde.e))) };
    desde = { x: 0, y: 0, e: 0 }; giroBase = null; perdidos = 0;
  }
  // Un calculo por cuadro de video: el envase y la imagen cambian a la vez.
  const pedir = () => { cuadro = conCuadros ? video.requestVideoFrameCallback(pintar) : requestAnimationFrame((t) => pintar(t)); };
  function pintar(ahora: number, datos?: { captureTime?: number }) {
    if (!activo) return;
    pedir();
    if (!lecturas.length) return;
    const m = giroEn(datos?.captureTime ?? ahora - RETRASO);
    if (!ancla) { anclar(m); clearTimeout(reloj); guia.textContent = 'Fijo en su punto. Mueve el celular despacio. Se sostiene mejor sobre una mesa con vetas o textura.'; }
    const { punto, arriba, x, y } = ancla!;
    const p = caer(m, punto), q = caer(m, punto.map((n, i) => n + arriba[i]) as V3);
    objeto.style.visibility = p && q ? '' : 'hidden'; // detras o muy a un lado: fuera de la vista
    if (!p || !q) return cerrarTramo();
    corregir(m, p);
    const meta = { x: p.x + base.x + desde.x - x, y: p.y + base.y + desde.y - y, r: Math.atan2(q.x - p.x, p.y - q.y), e: base.e * (1 + desde.e) };
    const salto = Math.atan2(Math.sin(meta.r - vista.r), Math.cos(meta.r - vista.r));
    // Quieto, filtra el temblor; en movimiento, sigue a la imagen sin retraso.
    const k = Math.min(1, .25 + Math.hypot(meta.x - vista.x, meta.y - vista.y) / 6);
    vista = { x: vista.x + (meta.x - vista.x) * k, y: vista.y + (meta.y - vista.y) * k, r: vista.r + salto * Math.max(.2, k * .6), e: vista.e + (meta.e - vista.e) * .2 };
    objeto.style.transform = `translate(${vista.x.toFixed(2)}px,${vista.y.toFixed(2)}px) rotate(${vista.r.toFixed(4)}rad) scale(${vista.e.toFixed(4)})`;
  }
  function soltar(aviso = LIBRE) {
    turno++; activo = false; if (conCuadros) video.cancelVideoFrameCallback(cuadro); else cancelAnimationFrame(cuadro); clearTimeout(reloj);
    removeEventListener('deviceorientation', leer);
    lecturas = []; ancla = null;
    objeto.style.transform = objeto.style.visibility = '';
    delete app.dataset.fijo; boton.textContent = 'Fijar aquí'; guia.textContent = aviso;
  }
  async function fijar() {
    const mio = ++turno;
    activo = true;
    // iPhone pide permiso para leer el movimiento, y solo lo acepta desde un toque.
    const permitir = (window.DeviceOrientationEvent as unknown as { requestPermission?: () => Promise<string> } | undefined)?.requestPermission;
    const permiso = permitir ? await permitir.call(DeviceOrientationEvent).catch(() => 'denied') : 'granted';
    if (mio !== turno) return;
    if (permiso !== 'granted') return soltar('Para fijarlo hay que permitir el movimiento. Cierra la pestaña, vuelve a abrir la página y acepta el permiso.');
    addEventListener('deviceorientation', leer);
    app.dataset.fijo = ''; boton.textContent = 'Soltar';
    reloj = window.setTimeout(() => soltar('Este equipo no informa su movimiento, así que no se puede fijar aquí.'), 1500);
    pedir();
  }
  boton.addEventListener('click', () => { if (activo) soltar(); else fijar(); });
  new MutationObserver(() => { if (app.dataset.camara === undefined) soltar(); }).observe(app, { attributeFilter: ['data-camara'] });
  screen.orientation?.addEventListener('change', () => { if (activo) soltar(); });
}
