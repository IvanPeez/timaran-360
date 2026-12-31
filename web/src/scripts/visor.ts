import '@google/model-viewer';
import type { ModelViewerElement } from '@google/model-viewer';
import base from '../datos/camara.json';
import { camaraDe } from '../datos/encuadrar';
import { enlaceCotizar } from '../datos/contacto';
import { cm } from '../datos/formato';
import { RAIZ, enlaceEnvase } from '../datos/ruta';
import type { Cargador } from './cargador';
import { mostrarEscala } from './escala';
import { focal } from './fijar';

type V3 = [number, number, number];
interface Color { id: string; nombre: string; luz: string; exposicion?: number }
let camara = base; // se ajusta a la altura del envase en iniciarVisor
interface Datos { id: string; nombre: string; ml?: number; medidas: Record<'alto' | 'ancho' | 'fondo', number> & { alto_sin_tapa?: number }; colores: Color[] }
interface Linea { p: string; q: string; trazos: SVGLineElement[] }

const pos = (p: V3) => p.map((q) => q / 1000 + 'm').join(' ');
const limitar = (v: number, a: number, b: number) => Math.min(Math.max(v, a), b);

/** Lineas de medida ancladas al espacio del envase. Pasan solas al lado que mira a la camara. */
function crearCotas(visor: ModelViewerElement, escena: HTMLElement, medidas: Datos['medidas']) {
  const svg = escena.querySelector<SVGSVGElement>('#lineas')!, app = escena.closest<HTMLElement>('.app')!;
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
    const et = document.createElement('div'); et.className = 'cota oculto tenue'; et.setAttribute('aria-hidden', 'true');
    et.innerHTML = `<small>${nombre}</small> ${cm(valor)}`; escena.append(et);
    return { et, lineas, baja, w: 0, h: 0 };
  };
  const cotas = [
    cota('Alto', y, [-x - aire, 0, z + aire / 2], [-x - aire, y, z + aire / 2], [1, 0, 0], false),
    cota('Ancho', medidas.ancho, [-x, 0, z + aire], [x, 0, z + aire], [0, 0, 1], true),
    cota('Fondo', medidas.fondo, [x + aire, 0, z], [x + aire, 0, -z], [1, 0, 0], true),
  ];

  const quieto = matchMedia('(prefers-reduced-motion: reduce)');
  let soloAlto = false; // sin la tapa, el ancho y el fondo ya no son los del envase
  let ver = false, listo = false, sx = 1, sz = 1;
  let avance = 1, cuadro = 0, salida = 0; // avance: cuanto se ha trazado, de 0 a 1
  function ubicar() {
    const g = visor.getCameraOrbit().theta, s = Math.sin(g);
    const nx = s < -.08 ? -1 : s > .08 ? 1 : sx, nz = Math.cos(g) < 0 ? -1 : 1;
    if (nx === sx && nz === sz) return;
    sx = nx; sz = nz;
    for (const { e, mm } of puntos) visor.updateHotspot({ name: e.slot, position: pos([mm[0] * sx, mm[1], mm[2] * sz]) });
  }
  // Los tamanos se miden solo cuando cambian: leerlos en cada cuadro frena el giro.
  let W = 0, H = 0;
  function medir() {
    W = escena.clientWidth; H = escena.clientHeight;
    app.style.setProperty('--alto', `${H}px`); // el piso y la portada dependen del tamano del escenario
    app.style.setProperty('--ancho', `${W}px`);
    for (const c of cotas) { c.w = c.et.offsetWidth; c.h = c.et.offsetHeight; }
  }
  function dibujar() {
    const si = (ver || salida > 0) && listo;
    svg.classList.toggle('oculto', !si);
    for (const { et, lineas, baja, w, h } of cotas) {
      const esta = si && !(soloAlto && baja);
      et.classList.toggle('oculto', !esta);
      if (!esta) { for (const l of lineas) for (const t of l.trazos) t.classList.add('oculto'); continue; }
      let largo = 0;
      lineas.forEach((l, i) => {
        const p = visor.queryHotspot(l.p)?.canvasPosition, q = visor.queryHotspot(l.q)?.canvasPosition;
        if (!p || !q) return;
        // La linea crece de un extremo al otro; cada remate aparece cuando la linea pasa por el.
        const f = i === 0 ? avance : i === 1 ? Number(avance > 0) : Number(avance >= 1);
        const x2 = p.x + (q.x - p.x) * f, y2 = p.y + (q.y - p.y) * f;
        for (const t of l.trazos) for (const [k, v] of Object.entries({ x1: p.x, y1: p.y, x2, y2 })) t.setAttribute(k, String(v));
        if (i) return;
        largo = Math.hypot(p.x - q.x, p.y - q.y);
        let x0 = (p.x + q.x) / 2, y0 = (p.y + q.y) / 2;
        if (baja && largo) { // la etiqueta va por fuera de la linea, sin taparla
          const s = p.x > q.x ? 1 : -1, nx = s * (q.y - p.y) / largo, ny = s * (p.x - q.x) / largo;
          const d = Math.abs(nx) * w / 2 + Math.abs(ny) * h / 2 + 8;
          x0 += nx * d; y0 += ny * d;
          if (x0 + w / 2 > W - 6 || x0 - w / 2 < 6) y0 = Math.max(p.y, q.y) + h / 2 + 8; // sin sitio al lado: debajo
        }
        const cx = limitar(x0 - w / 2, 6, W - w - 6), cy = limitar(y0 - h / 2, 6, H - h - 6);
        et.style.transform = `translate(${cx}px,${cy}px)`;
      });
      const dePunta = largo < 34; // vista casi de punta: la medida no se lee
      et.classList.toggle('oculto', dePunta);
      lineas.forEach((l, i) => l.trazos.forEach((t) => t.classList.toggle('oculto', dePunta || (i === 2 && avance < 1) || avance === 0)));
    }
  }
  const tenue = (lineas: boolean, cifras: boolean) => {
    svg.classList.toggle('tenue', lineas);
    for (const { et } of cotas) et.classList.toggle('tenue', cifras);
  };
  /** 280 ms de trazo y luego la cifra. Se puede apagar a mitad de camino. */
  function trazar() {
    cancelAnimationFrame(cuadro); clearTimeout(salida); salida = 0;
    avance = quieto.matches ? 1 : 0;
    ubicar(); tenue(false, true); dibujar();
    let inicio = 0;
    const paso = (ahora: number) => {
      inicio ||= ahora;
      const t = quieto.matches ? 1 : Math.min((ahora - inicio) / 280, 1);
      avance = 1 - (1 - t) ** 3;
      dibujar();
      if (t < 1) cuadro = requestAnimationFrame(paso); else tenue(false, false);
    };
    cuadro = requestAnimationFrame(paso);
  }
  // Un solo dibujo por cuadro. Sigue dos cuadros mas porque los puntos se proyectan con retraso.
  let faltan = 0, pedido = 0;
  const seguir = () => { dibujar(); pedido = --faltan > 0 ? requestAnimationFrame(seguir) : 0; };
  const redibujar = () => {
    if (!ver || !listo) return;
    ubicar(); faltan = 3;
    pedido ||= requestAnimationFrame(seguir);
  };
  visor.addEventListener('camera-change', redibujar);
  new ResizeObserver(() => { medir(); redibujar(); }).observe(escena);
  document.fonts.ready.then(medir);
  return {
    /** El alto cambia al quitar la tapa. */
    alto(mm: number, solo: boolean) {
      soloAlto = solo;
      for (const { e, mm: p } of puntos) if (p[1] > 0) { p[1] = mm; visor.updateHotspot({ name: e.slot, position: pos([p[0] * sx, mm, p[2] * sz]) }); }
      cotas[0].et.innerHTML = `<small>Alto</small> ${cm(mm)}`; medir(); redibujar();
    },
    listo() { if (listo) return redibujar(); listo = true; if (ver) trazar(); },
    mostrar(si: boolean) {
      if (si === ver) return;
      ver = si;
      if (!listo) return;
      if (si) return trazar();
      cancelAnimationFrame(cuadro); clearTimeout(salida);
      tenue(true, true);
      salida = window.setTimeout(() => { salida = 0; dibujar(); }, 160);
    },
  };
}

/** Pestanas de herramientas: clic, flechas, Inicio y Fin. Una herramienta a la vez. */
function crearHerramientas(app: HTMLElement) {
  const tabs = [...app.querySelectorAll<HTMLButtonElement>('[role=tab]')];
  const abrir = (tab: HTMLButtonElement) => {
    tab.parentElement!.style.setProperty('--i', String(tabs.indexOf(tab)));
    for (const t of tabs) {
      const si = t === tab;
      t.setAttribute('aria-selected', String(si)); t.tabIndex = si ? 0 : -1;
      app.querySelector(`#panel-${t.dataset.herramienta}`)!.toggleAttribute('data-activo', si);
    }
  };
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => { abrir(t); app.dispatchEvent(new Event('herramienta')); });
    t.addEventListener('keydown', (e) => {
      const paso = { ArrowRight: i + 1, ArrowDown: i + 1, ArrowLeft: i - 1, ArrowUp: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
      if (paso === undefined) return;
      e.preventDefault();
      const destino = tabs[(paso + tabs.length) % tabs.length];
      abrir(destino); destino.focus();
    });
  });
  const vertical = matchMedia('(min-width: 1100px)');
  const orientar = () => app.querySelector('[role=tablist]')!.setAttribute('aria-orientation', vertical.matches ? 'vertical' : 'horizontal');
  vertical.addEventListener('change', orientar); orientar();
}

/** El envase entra girando hasta su posicion. Lo mueve el propio visor: si alguien lo arrastra, manda el dedo. */
async function entrar(visor: ModelViewerElement) {
  const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!quieto) {
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); // primer cuadro ya dibujado
    visor.interpolationDecay = 160;
  }
  visor.cameraOrbit = camara.reposo; // la pagina lo carga 25 grados mas alla, igual que la portada
  await visor.updateComplete;
  if (quieto) return visor.jumpCameraToGoal();
  await new Promise((r) => setTimeout(r, 900));
  visor.interpolationDecay = 50; // el valor normal del visor al girar con el dedo
}

const MIRADA = .45; // m. Distancia normal entre el celular y un envase puesto en la mesa

/** Porcentaje de tamano: aparece al pellizcar o usar la rueda y se va solo.
 *  En la pagina, 100 % es la vista inicial. Sobre la camara, 100 % es el tamano real del envase visto a 45 cm. */
function crearEscala(visor: ModelViewerElement, rotulo: HTMLElement, app: HTMLElement) {
  const video = app.querySelector<HTMLVideoElement>('#camara')!, inicial = parseFloat(camara.reposo.split(' ')[2]);
  // El lente queda fijo (min y max-field-of-view): asi pellizcar solo mueve la camara y el porcentaje es exacto.
  const abre = () => Math.tan(visor.getFieldOfView() * Math.PI / 360);
  const tamano = () => 1 / (visor.getCameraOrbit().radius * abre());
  let cien = 0, previo = 100, listo = false;
  const porcentaje = () => Math.round(tamano() / cien * 100);
  const poner = (radio: number) => {
    const { theta, phi } = visor.getCameraOrbit();
    visor.cameraOrbit = `${theta}rad ${phi}rad ${radio}m`;
  };
  visor.addEventListener('camera-change', () => {
    if (!listo) return;
    const p = porcentaje();
    if (p === previo) return;
    previo = p; mostrarEscala(rotulo, p);
  });
  // Cerca de 100 % se ajusta solo, igual que en el AR.
  const ajustar = () => window.setTimeout(() => { const p = porcentaje(); if (listo && p !== 100 && Math.abs(p - 100) <= 6) poner(visor.getCameraOrbit().radius * p / 100); }, 250);
  visor.addEventListener('touchend', ajustar);
  app.addEventListener('camara-lista', async () => {
    visor.maxCameraOrbit = 'auto 95deg 2m'; await visor.updateComplete;
    cien = 2 * focal(video) / (MIRADA * visor.clientHeight); // tamano en pantalla = foco / distancia
    poner(1 / (cien * abre())); previo = 0;
  });
  new MutationObserver(() => {
    if (app.dataset.camara !== undefined || visor.maxCameraOrbit === camara.maximo) return;
    cien = 1 / (inicial * Math.tan(parseFloat(camara.campo) * Math.PI / 360)); poner(inicial);
    window.setTimeout(() => { if (app.dataset.camara === undefined) visor.maxCameraOrbit = camara.maximo; }, 600);
  }).observe(app, { attributeFilter: ['data-camara'] });
  return () => { cien = tamano(); previo = 100; listo = true; }; // la entrada termino: esta es la vista inicial
}

/** La pagina muestra los modelos ligeros (herramientas/ligeros.mjs). Scene Viewer no garantiza leerlos: el enlace que lo abre
 *  vuelve al .glb aprobado. Ese enlace es interno del visor; si algun dia no se encuentra, Android usa siempre el aprobado. */
function usarLigero(visor: HTMLElement) {
  if (!/Android/.test(navigator.userAgent)) return true;
  const clave = Object.getOwnPropertySymbols(visor).find((s) => s.description === 'arAnchor');
  const enlace = clave && (visor as unknown as Record<symbol, HTMLAnchorElement>)[clave];
  enlace?.addEventListener('click', () => { enlace.href = enlace.href.replace(/ligero(%2F|\/)/i, ''); if (visor.closest('[data-sin-tapa]')) enlace.href = enlace.href.replace('.glb', '_sin-tapa.glb'); });
  return !!enlace;
}

/** Quita y pone la tapa sin cargar otro modelo: es una pieza suelta del .glb. Sirve igual dentro del AR de Android.
 *  Usa la escena interna del visor; si algun dia no se encuentra, el boton no aparece. */
function crearTapa(visor: ModelViewerElement, app: HTMLElement, datos: Datos, cotas: ReturnType<typeof crearCotas>) {
  const boton = app.querySelector<HTMLButtonElement>('#tapa'), sinTapa = datos.medidas.alto_sin_tapa;
  if (!boton || !sinTapa) return;
  interface Pieza { name: string; visible: boolean; position: { y: number }; material?: { opacity: number; transparent: boolean; needsUpdate: boolean }; traverse(f: (p: Pieza) => void): void }
  const SUBE = .022, PONER = 260, QUITAR = 200; // m y ms
  const quieto = matchMedia('(prefers-reduced-motion: reduce)'), alto = app.querySelector<HTMLElement>('#alto')!;
  let puesta = true, avance = 1, desde = 1, cuadro = 0, inicio = 0, y0 = 0; // avance: 1 puesta, 0 fuera
  let escena: (Pieza & { queueRender(): void }) | undefined, tapa: Pieza | undefined;
  const pintar = () => {
    if (!tapa || !escena) return;
    tapa.visible = avance > 0; tapa.position.y = y0 + (quieto.matches ? 0 : SUBE * (1 - avance));
    tapa.traverse(({ material: m }) => { if (!m) return; const mezcla = avance < 1; if (m.transparent !== mezcla) { m.transparent = mezcla; m.needsUpdate = true; } m.opacity = avance; });
    escena.queueRender();
  };
  const mover = (ahora: number) => {
    const meta = Number(puesta), k = limitar((ahora - inicio) / (puesta ? PONER : QUITAR), 0, 1);
    avance = k < 1 ? desde + (meta - desde) * (1 - (1 - k) ** 3) : meta; pintar(); // arranca rapido y se asienta, tambien si la cambian a mitad de camino
    cuadro = k < 1 ? requestAnimationFrame(mover) : 0;
  };
  boton.addEventListener('click', () => {
    puesta = !puesta;
    boton.textContent = puesta ? 'Quitar tapa' : 'Poner tapa';
    app.toggleAttribute('data-sin-tapa', !puesta);
    const mm = puesta ? datos.medidas.alto : sinTapa; alto.textContent = cm(mm); cotas.alto(mm, !puesta);
    app.dispatchEvent(new Event('tapa')); // el iPhone baja el archivo que corresponde (ar.ts)
    // Dentro del AR la pagina no recibe cuadros de animacion: cambia de una vez.
    cancelAnimationFrame(cuadro);
    if (boton.dataset.ar !== undefined) { avance = Number(puesta); return pintar(); }
    desde = avance; inicio = performance.now(); cuadro = requestAnimationFrame(mover);
  });
  visor.addEventListener('load', () => { // cada color trae su propia tapa: queda como estaba la anterior
    const clave = Object.getOwnPropertySymbols(visor).find((s) => s.description === 'scene');
    escena = clave && (visor as unknown as Record<symbol, typeof escena>)[clave]; const piezas: Pieza[] = [];
    escena?.traverse((p) => { if (p.name === 'tapa') piezas.push(p); });
    tapa = piezas[0]; boton.hidden = !tapa; if (!tapa) return;
    y0 = tapa.position.y; pintar();
  });
}

/** El visor anuncia el giro y la carga en ingles: aqui van en espanol para el lector de pantalla. */
function traducir(visor: ModelViewerElement) {
  const lados = { front: 'frente', right: 'lado derecho', back: 'parte de atrás', left: 'lado izquierdo' }, alturas = { '': '', 'upper-': ', desde arriba', 'lower-': ', desde abajo' };
  const textos: Record<string, string> = { 'interaction-prompt': 'Usa las flechas para girarlo y las teclas de página para acercarlo.' };
  for (const [a, altura] of Object.entries(alturas)) for (const [l, lado] of Object.entries(lados)) textos[a + l] = `Vista: ${lado}${altura}`;
  visor.a11y = JSON.stringify(textos);
  const fijos: Record<string, string> = { 'Loading 3D model': 'Cargando el envase', 'Live announcements': 'Avisos del visor', 'View in your space': 'Ver en mi espacio', 'Exit AR': 'Salir de la realidad aumentada' };
  for (const [ingles, texto] of Object.entries(fijos)) visor.shadowRoot?.querySelector(`[aria-label="${ingles}"]`)?.setAttribute('aria-label', texto);
}

export function iniciarVisor(app: HTMLElement, cargador: Cargador) {
  const datos: Datos = JSON.parse(app.dataset.visor!);
  const $ = <T extends HTMLElement>(id: string) => app.querySelector<T>(`#${id}`)!;
  const visor = $<ModelViewerElement>('visor'), fallo = $('fallo');
  camara = camaraDe(base, datos.medidas.alto);
  const cotas = crearCotas(visor, $('objeto'), datos.medidas);
  crearTapa(visor, app, datos, cotas);
  const radios = [...app.querySelectorAll<HTMLInputElement>('input[name=color]')];
  const fichas = [...app.querySelectorAll<HTMLAnchorElement>('[data-envase]')];
  const quieto = matchMedia('(prefers-reduced-motion: reduce)');
  crearHerramientas(app);
  traducir(visor);
  const escalaLista = crearEscala(visor, $('escala'), app);

  // La miniatura elegida es la que crece en la pagina siguiente (ver base.css).
  const nombrar = (f?: HTMLElement) => { for (const g of fichas) g.querySelector('img')!.style.viewTransitionName = g === f ? 'envase' : ''; };
  for (const f of fichas) f.addEventListener('click', (e) => { if (f.ariaCurrent) e.preventDefault(); else nombrar(f); });
  addEventListener('pageshow', () => nombrar());

  // Las medidas se prenden y apagan aparte de la herramienta abierta, y se recuerda la eleccion.
  const medir = $<HTMLInputElement>('medir');
  try { medir.checked = localStorage.getItem('ver-medidas') !== 'no'; } catch { /* sin almacenamiento: prendidas */ }
  // En la entrada del catalogo las medidas esperan: se trazan al llegar al visor.
  cotas.mostrar(medir.checked && app.dataset.entrada === undefined);
  app.addEventListener('entrada-fin', () => cotas.mostrar(medir.checked));
  medir.addEventListener('change', () => {
    cotas.mostrar(medir.checked);
    try { localStorage.setItem('ver-medidas', medir.checked ? 'si' : 'no'); } catch { /* sin almacenamiento */ }
  });

  const ligero = usarLigero(visor);

  let otro: AbortController | undefined; // el color anterior deja de escuchar a la tapa
  function elegir(id: string | null) {
    const c = datos.colores.find((q) => q.id === id) ?? datos.colores[0];
    otro?.abort();
    const cambia = !!visor.src;
    if (cambia) app.classList.add('cambiando');
    const ruta = `${RAIZ}modelos/${datos.id}/${c.id}`;
    fallo.hidden = true;
    // iPhone: un archivo con todos los colores y un panel que se toca dentro del AR (npm run panel-ar).
    const deIphone = () => visor.setAttribute('ios-src', `${RAIZ}modelos/${datos.id}/panel/${c.id}${app.dataset.sinTapa === undefined ? '' : '_sin-tapa'}.usdz`);
    deIphone(); app.addEventListener('tapa', deIphone, { signal: (otro = new AbortController()).signal });
    visor.src = ligero ? ruta.replace(/([^/]+)$/, 'ligero/$1.glb') : `${ruta}.glb`;
    visor.exposure = c.exposicion ?? 1;
    const rotulo = $('color-actual'); rotulo.textContent = c.nombre;
    if (cambia && !quieto.matches) rotulo.animate({ opacity: [0, 1], filter: ['blur(6px)', 'blur(0)'], translate: ['0 6px', '0 0'] }, { duration: 300, easing: 'cubic-bezier(.22,1,.36,1)' });
    app.style.setProperty('--luz', c.luz); // cada color recibe el haz desde otro punto de la pared
    // Los demas envases se ofrecen en este mismo color, si lo tienen.
    for (const f of fichas) if (f.dataset.colores!.split(' ').includes(c.id)) {
      f.href = enlaceEnvase(f.dataset.enlace!, c.id);
      f.querySelector('img')!.src = `${RAIZ}modelos/${f.dataset.envase}/${c.id}.webp`;
    }
    for (const r of radios) r.checked = r.value === c.id;
    app.dispatchEvent(new Event('color'));
    $<HTMLAnchorElement>('cotizar').href = enlaceCotizar(datos.nombre, c.nombre, datos.ml);
    const url = new URL(location.href); url.searchParams.set('color', c.id);
    history.replaceState(null, '', url);
  }

  for (const r of radios) r.addEventListener('change', () => elegir(r.value));
  const revisarAR = () => { $('verar').hidden = $('aviso').hidden = !visor.canActivateAR; };
  let entro = false;
  visor.addEventListener('load', async () => {
    revisarAR();
    // El navegador puede tardar en confirmar el AR: se revisa otra vez antes de darlo por ausente.
    if (!visor.canActivateAR) setTimeout(() => { revisarAR(); if (!visor.canActivateAR) app.dispatchEvent(new Event('sin-ar')); }, 1500);
    app.classList.remove('cambiando');
    if (!entro) {
      entro = true;
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      await cargador.completar();
      $('portada').hidden = true; // el 3D ya esta dibujado en el mismo sitio
      await entrar(visor);
      escalaLista();
    }
    cotas.listo();
  });
  visor.addEventListener('error', () => {
    app.classList.remove('cambiando');
    $('verar').hidden = $('aviso').hidden = true;
    fallo.textContent = 'No se pudo cargar el envase. Revisa tu conexión y vuelve a abrir la página.';
    fallo.hidden = false;
    app.dispatchEvent(new Event('sin-ar'));
  });
  elegir(new URLSearchParams(location.search).get('color'));
}
