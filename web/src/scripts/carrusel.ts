/** Carrusel de colores y envases: se arrastra, se toca una pieza del lado o se usan las flechas. Nunca avanza solo.
 *  Colores: la que queda al centro es la elegida. Envases: arrastrar solo muestra; abrir otro pide un toque. */
import { lugar } from '../datos/carrusel';

const RIGIDEZ = 170, FRENO = 26; // resorte sin rebote: llega y se queda
export function iniciarCarruseles(app: HTMLElement) {
  for (const c of app.querySelectorAll<HTMLElement>('[data-carrusel]')) iniciar(app, c);
}

function iniciar(app: HTMLElement, caja: HTMLElement) {
  const piezas = [...caja.children] as HTMLElement[], n = piezas.length, quieto = matchMedia('(prefers-reduced-motion: reduce)');
  const vuelta = (i: number) => ((i % n) + n) % n;
  const elegida = () => Math.max(0, piezas.findIndex((p) => p.querySelector(':checked, [aria-current]')));
  let pos = elegida(), meta = pos, v = 0, cuadro = 0, antes = 0;

  const colocar = () => piezas.forEach((p, i) => {
    const l = lugar(i, pos, n);
    p.style.transform = l.transform; p.style.opacity = l.opacity; p.style.zIndex = l.zIndex; p.style.pointerEvents = l.toca ? '' : 'none';
    p.toggleAttribute('data-centro', vuelta(Math.round(pos)) === i);
  });
  function mover(ahora: number) {
    let dt = Math.min((ahora - antes) / 1000, .064); antes = ahora;
    for (; dt > 0; dt -= .008) { const h = Math.min(dt, .008); v += ((meta - pos) * RIGIDEZ - v * FRENO) * h; pos += v * h; }
    const llego = Math.abs(meta - pos) < .002 && Math.abs(v) < .02;
    if (llego) { pos = meta = vuelta(meta); v = 0; }
    colocar(); cuadro = llego ? 0 : requestAnimationFrame(mover);
  }
  const andar = () => {
    if (quieto.matches) { pos = meta = vuelta(meta); v = 0; return colocar(); }
    if (!cuadro) { antes = performance.now(); cuadro = requestAnimationFrame(mover); }
  };
  /** Va a la pieza i por el camino corto. */
  const ir = (i: number) => {
    let d = vuelta(i - meta); if (n > 2 && d > n / 2) d -= n;
    meta = n > 2 ? meta + d : i; andar();
  };

  let x0 = 0, p0 = 0, dedo = -1, arrastra = false, previoX = 0, previoT = 0, ritmo = 0, paso = 1;
  caja.addEventListener('pointerdown', (e) => {
    if (e.button || dedo !== -1) return;
    dedo = e.pointerId; x0 = previoX = e.clientX; previoT = e.timeStamp; ritmo = 0; arrastra = false; paso = piezas[0].offsetWidth * 1.04;
  });
  caja.addEventListener('pointermove', (e) => {
    if (e.pointerId !== dedo) return;
    if (!arrastra) {
      if (Math.abs(e.clientX - x0) < 6) return;
      arrastra = true; caja.setPointerCapture(dedo); cancelAnimationFrame(cuadro); cuadro = 0; v = 0; p0 = pos; x0 = e.clientX; caja.dataset.arrastra = '';
    }
    const ms = e.timeStamp - previoT;
    if (ms > 0) { ritmo = ritmo * .6 + (e.clientX - previoX) / ms * .4; previoX = e.clientX; previoT = e.timeStamp; }
    pos = p0 - (e.clientX - x0) / paso; if (n < 3) pos = Math.min(Math.max(pos, -.3), n - .7);
    colocar();
  });
  const soltar = (e: PointerEvent) => {
    if (e.pointerId !== dedo) return;
    dedo = -1; if (!arrastra) return;
    delete caja.dataset.arrastra;
    if (e.timeStamp - previoT > 90) ritmo = 0; // se detuvo antes de soltar
    v = -ritmo * 1000 / paso;
    meta = e.type === 'pointercancel' ? Math.round(pos) : Math.round(pos + Math.min(Math.max(v * .14, -1.5), 1.5));
    if (n < 3) meta = Math.min(Math.max(meta, 0), n - 1);
    andar();
    const radio = piezas[vuelta(meta)].querySelector<HTMLInputElement>('input[type=radio]');
    if (radio && !radio.checked) { radio.checked = true; radio.dispatchEvent(new Event('change', { bubbles: true })); }
    setTimeout(() => { arrastra = false; });
  };
  caja.addEventListener('pointerup', soltar); caja.addEventListener('pointercancel', soltar);
  caja.addEventListener('click', (e) => { if (arrastra) { e.preventDefault(); e.stopPropagation(); } }, true); // soltar no es tocar
  caja.addEventListener('dragstart', (e) => e.preventDefault());

  const deQuien = (e: Event) => piezas.findIndex((p) => p.contains(e.target as Node));
  caja.addEventListener('change', (e) => { const i = deQuien(e); if (vuelta(meta) !== i) ir(i); });
  caja.addEventListener('focusin', (e) => { if ((e.target as HTMLElement).matches('a:focus-visible')) ir(deQuien(e)); }); // con teclado, la enfocada viene al centro
  if (caja.querySelector('input')) app.addEventListener('color', () => ir(elegida()));
  // Los envases siempre abren mostrando el actual.
  else app.addEventListener('herramienta', () => ir(elegida()));
  colocar();
}
