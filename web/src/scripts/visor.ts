import '@google/model-viewer';
import type { ModelViewerElement } from '@google/model-viewer';

type V3 = [number, number, number];
interface Color { id: string; nombre: string; escena: [string, string] }
interface Datos { id: string; medidas: Record<'alto' | 'ancho' | 'fondo', number>; colores: Color[] }
interface Linea { p: string; q: string; trazos: SVGLineElement[] }

const cm = (mm: number) => (mm / 10).toLocaleString('es', { maximumFractionDigits: 1 }) + ' cm';
const pos = (p: V3) => p.map((q) => q / 1000 + 'm').join(' ');
const limitar = (v: number, a: number, b: number) => Math.min(Math.max(v, a), b);

/** Lineas de medida ancladas al espacio del envase. Pasan solas al lado que mira a la camara. */
function crearCotas(visor: ModelViewerElement, escena: HTMLElement, medidas: Datos['medidas']) {
  const svg = escena.querySelector<SVGSVGElement>('#lineas')!;
  const x = medidas.ancho / 2, z = medidas.fondo / 2, y = medidas.alto;
  const aire = 8, tope = 2.5; // mm entre el envase y la linea, y medio largo del remate
  const puntos: { e: HTMLElement; mm: V3 }[] = [];

  const punto = (mm: V3) => {
    const e = document.createElement('div');
    e.slot = `hotspot-${puntos.length}`; e.className = 'punto';
    e.dataset.position = pos(mm); e.dataset.normal = '0m 1m 0m';
    visor.append(e); puntos.push({ e, mm });
    return e.slot;
  };
  const trazo = (clase: string) => {
    const l = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    l.setAttribute('class', clase); return svg.appendChild(l);
  };
  const cota = (nombre: string, valor: number, a: V3, b: V3, eje: V3, baja: boolean) => {
    const mas = (p: V3, f: number) => p.map((q, i) => q + f * eje[i]) as V3;
    const pares: [V3, V3][] = [[a, b], [mas(a, -tope), mas(a, tope)], [mas(b, -tope), mas(b, tope)]];
    const bordes = pares.map(() => trazo('borde')); // contorno oscuro: la linea se lee sobre cualquier fondo
    const lineas: Linea[] = pares.map(([p, q], i) => ({ p: punto(p), q: punto(q), trazos: [bordes[i], trazo('')] }));
    const et = document.createElement('div'); et.className = 'cota oculto'; et.setAttribute('aria-hidden', 'true');
    et.innerHTML = `<small>${nombre}</small> ${cm(valor)}`; escena.append(et);
    return { et, lineas, baja };
  };
  const cotas = [
    cota('Alto', y, [-x - aire, 0, z + aire / 2], [-x - aire, y, z + aire / 2], [1, 0, 0], false),
    cota('Ancho', medidas.ancho, [-x, 0, z + aire], [x, 0, z + aire], [0, 0, 1], true),
    cota('Fondo', medidas.fondo, [x + aire, 0, z], [x + aire, 0, -z], [1, 0, 0], true),
  ];

  let ver = true, listo = false, sx = 1, sz = 1;
  function ubicar() {
    const g = visor.getCameraOrbit().theta, s = Math.sin(g);
    const nx = s < -.08 ? -1 : s > .08 ? 1 : sx, nz = Math.cos(g) < 0 ? -1 : 1;
    if (nx === sx && nz === sz) return;
    sx = nx; sz = nz;
    for (const { e, mm } of puntos) visor.updateHotspot({ name: e.slot, position: pos([mm[0] * sx, mm[1], mm[2] * sz]) });
  }
  function dibujar() {
    const si = ver && listo, W = escena.clientWidth, H = escena.clientHeight;
    svg.classList.toggle('oculto', !si);
    for (const { et, lineas, baja } of cotas) {
      et.classList.toggle('oculto', !si);
      if (!si) continue;
      let largo = 0;
      lineas.forEach((l, i) => {
        const p = visor.queryHotspot(l.p)?.canvasPosition, q = visor.queryHotspot(l.q)?.canvasPosition;
        if (!p || !q) return;
        for (const t of l.trazos) for (const [k, v] of Object.entries({ x1: p.x, y1: p.y, x2: q.x, y2: q.y })) t.setAttribute(k, String(v));
        if (i) return;
        largo = Math.hypot(p.x - q.x, p.y - q.y);
        const w = et.offsetWidth, h = et.offsetHeight;
        const cx = limitar((p.x + q.x) / 2 - w / 2, 6, W - w - 6);
        const cy = limitar((p.y + q.y) / 2 - h / 2 + (baja ? h * .75 : 0), 6, H - h - 6);
        et.style.transform = `translate(${cx}px,${cy}px)`;
      });
      const dePunta = largo < 34; // vista casi de punta: la medida no se lee
      et.classList.toggle('oculto', dePunta);
      for (const l of lineas) for (const t of l.trazos) t.classList.toggle('oculto', dePunta);
    }
  }
  const redibujar = () => { ubicar(); dibujar(); requestAnimationFrame(() => requestAnimationFrame(dibujar)); }; // los puntos se proyectan un cuadro despues
  visor.addEventListener('camera-change', redibujar);
  new ResizeObserver(redibujar).observe(escena);
  return {
    listo() { listo = true; redibujar(); },
    alternar() { ver = !ver; dibujar(); return ver; },
  };
}

export function iniciarVisor(app: HTMLElement) {
  const datos: Datos = JSON.parse(app.dataset.visor!);
  const $ = <T extends HTMLElement>(id: string) => app.querySelector<T>(`#${id}`)!;
  const visor = $<ModelViewerElement>('visor'), aviso = $('aviso');
  const cotas = crearCotas(visor, $('escena'), datos.medidas);
  const radios = [...app.querySelectorAll<HTMLInputElement>('input[name=color]')];

  function elegir(id: string | null) {
    const c = datos.colores.find((q) => q.id === id) ?? datos.colores[0];
    const ruta = `/modelos/${datos.id}/${c.id}`;
    visor.setAttribute('ios-src', `${ruta}.usdz`);
    visor.src = `${ruta}.glb`;
    $('color-actual').textContent = c.nombre;
    app.style.setProperty('--scene-1', c.escena[0]); app.style.setProperty('--scene-2', c.escena[1]);
    for (const r of radios) r.checked = r.value === c.id;
    const url = new URL(location.href); url.searchParams.set('color', c.id);
    history.replaceState(null, '', url);
  }

  for (const r of radios) r.addEventListener('change', () => elegir(r.value));
  visor.addEventListener('load', () => {
    cotas.listo();
    if (!visor.canActivateAR) { aviso.textContent = 'Arrastra para girar el envase.'; return; }
    $('verar').hidden = false;
    aviso.textContent = 'Para verlo a tamaño real, mueve el celular despacio sobre la mesa antes de colocarlo.';
  });
  visor.addEventListener('error', () => { aviso.textContent = 'No se pudo cargar el envase. Revisa tu conexión y vuelve a abrir la página.'; });
  $('medir').addEventListener('click', (e) => (e.currentTarget as HTMLElement).setAttribute('aria-pressed', String(cotas.alternar())));
  $('verar').addEventListener('click', () => visor.activateAR());
  elegir(new URLSearchParams(location.search).get('color'));
}
