/** Profundidad: el vidrio, la luz y el piso se desplazan a distinto ritmo.
 *  - Al girar el envase: en pantalla grande se mueve todo; en celular, solo la luz y el piso.
 *  - Con raton en pantalla grande; si se acerca a un panel, este se inclina hacia el y lo sigue.
 *  Con movimiento reducido no hace nada. */
import type { ModelViewerElement } from '@google/model-viewer';

interface Capa { deriva: number; sigue: number; giro: number; reposo: number; sube?: number }
const CAPAS: Record<string, Capa> = {
  //         deriva px, seguimiento px, giro en grados, giro en reposo
  luz:     { deriva: -18, sigue: 0,  giro: 0,  reposo: 0 },
  piso:    { deriva: 0,   sigue: 0,  giro: 0,  reposo: 0, sube: 520 }, // el horizonte sube al mirar desde arriba, sin retraso
  barra:   { deriva: 6,   sigue: 12, giro: 10, reposo: 7 },
  tarjeta: { deriva: 10,  sigue: 14, giro: 9,  reposo: -7 },
  boton:   { deriva: 4,   sigue: 10, giro: 14, reposo: 0 },
};
const ALCANCE = 200; // px desde el borde en que un panel empieza a notar el raton
const RESORTE = 9;   // mayor = responde mas rapido
const FRENTE = 28 * Math.PI / 180, ALTURA = 76 * Math.PI / 180; // camara en reposo
const limitar = (v: number) => Math.min(Math.max(v, -1), 1);

export function iniciarFlotar(app: HTMLElement) {
  const grande = matchMedia('(min-width: 1100px)');
  const raton = matchMedia('(min-width: 1100px) and (hover: hover) and (pointer: fine)');
  const quieto = matchMedia('(prefers-reduced-motion: reduce)');
  const visor = app.querySelector<ModelViewerElement>('model-viewer')!;
  const piezas = [...app.querySelectorAll<HTMLElement>('[data-flota]')].map((el) => {
    const capa = CAPAS[el.dataset.flota!];
    let luz: HTMLElement | null = null;
    if (capa.sigue) {
      const marco = document.createElement('span'); marco.className = 'reflejo'; marco.setAttribute('aria-hidden', 'true');
      luz = marco.appendChild(document.createElement('i')); el.prepend(marco);
    }
    // Estado: x, y, giro X, giro Y, luz x, luz y, luz
    return { el, capa, luz, caja: { x: 0, y: 0, w: 0, h: 0 }, v: [0, 0, 0, capa.reposo, 0, 0, 0], meta: [0, 0, 0, capa.reposo, 0, 0, 0] };
  });
  let orbitaX = 0, orbitaY = 0; // de -1 a 1, segun cuanto se ha girado el envase

  // Posicion sin transform: si se midiera la pieza ya movida, se perseguiria a si misma.
  function medir() {
    for (const p of piezas) {
      let x = 0, y = 0;
      for (let e: HTMLElement | null = p.el; e && e !== app; e = e.offsetParent as HTMLElement | null) { x += e.offsetLeft; y += e.offsetTop; }
      p.caja = { x, y, w: p.el.offsetWidth, h: p.el.offsetHeight };
    }
  }

  // Si el equipo no sostiene unos 35 cuadros por segundo mientras algo se mueve,
  // el vidrio deja de desenfocar, que es lo mas costoso. Pausas largas no cuentan: son pestanas ocultas.
  let lentos = 0, vistos = 0;
  function vigilar(ms: number) {
    if (ms > 250 || 'ligero' in app.dataset) return;
    vistos++; if (ms > 28) lentos++;
    if (vistos < 60) return;
    if (lentos > 30) app.dataset.ligero = '';
    vistos = lentos = 0;
  }

  let cuadro = 0, antes = 0;
  function pintar(ahora: number) {
    const ms = Math.max(ahora - antes, 0), k = 1 - Math.exp(-Math.min(ms / 1000, .05) * RESORTE);
    antes = ahora;
    if (ms) vigilar(ms);
    let detenido = true;
    for (const { el, luz, v, meta, capa } of piezas) {
      if (capa.sigue && !grande.matches) continue; // en celular solo se mueve el cuarto: mover el vidrio triplica el costo de cada cuadro
      for (let i = 0; i < v.length; i++) {
        const orbita = i === 0 ? orbitaX * capa.deriva : i === 1 ? orbitaY * (capa.sube ?? capa.deriva) : 0;
        const fin = meta[i] + orbita, falta = fin - v[i];
        if (Math.abs(falta) > .02) { v[i] += falta * (capa.sube ? 1 : k); detenido = false; } else v[i] = fin;
      }
      const mueve = `translate3d(${v[0].toFixed(2)}px,${v[1].toFixed(2)}px,0)`;
      el.style.transform = capa.sigue && grande.matches
        ? `perspective(1100px) ${mueve} rotateX(${v[2].toFixed(2)}deg) rotateY(${v[3].toFixed(2)}deg)` : mueve;
      if (luz) { luz.style.transform = `translate(${v[4].toFixed(1)}px,${v[5].toFixed(1)}px)`; luz.style.opacity = v[6].toFixed(3); }
    }
    cuadro = detenido ? 0 : requestAnimationFrame(pintar);
  }
  const mover = () => { if (!cuadro && !quieto.matches) { antes = performance.now(); cuadro = requestAnimationFrame(pintar); } };

  function apuntar(e: PointerEvent) {
    if (e.pointerType !== 'mouse') return;
    const nx = limitar(e.clientX / innerWidth * 2 - 1), ny = limitar(e.clientY / innerHeight * 2 - 1);
    for (const { capa, caja, meta } of piezas) {
      const dx = e.clientX - (caja.x + caja.w / 2), dy = e.clientY - (caja.y + caja.h / 2);
      const lejos = Math.hypot(Math.max(Math.abs(dx) - caja.w / 2, 0), Math.max(Math.abs(dy) - caja.h / 2, 0));
      const t = capa.sigue ? Math.max(1 - lejos / ALCANCE, 0) : 0, cerca = t * t * (3 - 2 * t);
      const ux = limitar(dx / (caja.w / 2 + ALCANCE)), uy = limitar(dy / (caja.h / 2 + ALCANCE));
      meta[0] = nx * capa.deriva + ux * capa.sigue * cerca;
      meta[1] = ny * capa.deriva + uy * capa.sigue * cerca;
      meta[2] = -uy * capa.giro * cerca;
      meta[3] = capa.reposo * (1 - cerca) + ux * capa.giro * cerca;
      meta[4] = dx + caja.w / 2; meta[5] = dy + caja.h / 2; meta[6] = cerca;
    }
    mover();
  }
  function soltar() {
    for (const { capa, meta } of piezas) { meta[0] = meta[1] = meta[2] = meta[6] = 0; meta[3] = capa.reposo; }
    mover();
  }
  visor.addEventListener('camera-change', () => {
    const o = visor.getCameraOrbit();
    orbitaX = -Math.sin(o.theta - FRENTE); orbitaY = limitar((o.phi - ALTURA) / ALTURA);
    mover();
  });

  function cambiar() {
    removeEventListener('pointermove', apuntar);
    document.documentElement.removeEventListener('pointerleave', soltar);
    if (quieto.matches) {
      cancelAnimationFrame(cuadro); cuadro = 0;
      for (const p of piezas) { p.el.style.transform = ''; if (p.luz) p.luz.style.opacity = '0'; }
      return;
    }
    for (const p of piezas) if (p.capa.sigue && !grande.matches) { p.el.style.transform = ''; if (p.luz) p.luz.style.opacity = '0'; }
    medir(); soltar();
    if (!raton.matches) return;
    addEventListener('pointermove', apuntar, { passive: true });
    document.documentElement.addEventListener('pointerleave', soltar);
  }
  new ResizeObserver(medir).observe(app);
  for (const p of piezas) if (p.capa.sigue) new ResizeObserver(medir).observe(p.el);
  for (const m of [grande, raton, quieto]) m.addEventListener('change', cambiar);
  cambiar();
}
