/** Cargador: la nube de puntos que se vuelve envase (nube.ts). Aparece al llegar, en cada cambio de envase y, si la descarga tarda, al cambiar de color.
 *  El ritmo lo pone nube.ts; el boton de AR no espera a que termine.
 *  Con movimiento reducido queda la foto del envase como antes. */
import type { ModelViewerElement } from '@google/model-viewer';
import { crearNube, type Camara, type Inicio, type Mensaje } from './nube';

export interface Cargador { completar(): Promise<void> }
export function iniciarCargador(app: HTMLElement): Cargador {
  const lienzo = app.querySelector<HTMLCanvasElement>('#nube')!, visor = app.querySelector<ModelViewerElement>('#visor')!;
  const quieto = matchMedia('(prefers-reduced-motion: reduce)'), raiz = document.documentElement;
  const nada = { completar: async () => {} };
  const alLlegar = app.dataset.formando !== undefined;
  if (quieto.matches) { delete app.dataset.formando; return nada; }

  const datos = JSON.parse(lienzo.dataset.nube!) as Inicio;
  let formada = () => {}, roto = false;
  const oir = (que: string) => { if (que === 'formada') formada(); else lienzo.hidden = true; };
  let enviar: (m: Mensaje) => void;
  try {
    const hilo = new Worker(new URL('./nube.hilo.ts', import.meta.url), { type: 'module' }), fuera = lienzo.transferControlToOffscreen();
    hilo.onmessage = (e) => oir(e.data); hilo.onerror = () => { roto = true; delete app.dataset.formando; lienzo.hidden = true; formada(); }; // si falla, vuelve la foto
    enviar = (m) => hilo.postMessage(m); hilo.postMessage({ t: 'inicio', d: datos, lienzo: fuera } satisfies Mensaje, [fuera]);
  } catch { // navegadores sin lienzo fuera de pantalla
    enviar = crearNube(lienzo, oir); enviar({ t: 'inicio', d: datos });
  }
  app.dataset.cargador = '';

  const medir = () => { const e = app.querySelector<HTMLElement>('#objeto')!; enviar({ t: 'tamano', w: e.clientWidth, h: e.clientHeight, dpr: Math.min(devicePixelRatio, 2) }); };
  const pintarse = () => { const c = getComputedStyle(raiz), v = (n: string) => c.getPropertyValue(n).trim().replace(/^#(.)(.)(.)$/, '#$1$1$2$2$3$3'); // el compilador acorta #ffffff
    enviar({ t: 'colores', tinta: v('--nube'), brillo: v('--nube-luz'), vidrio: v('--nube-vidrio') }); };
  medir(); pintarse();
  new ResizeObserver(medir).observe(app.querySelector('#objeto')!);
  new MutationObserver(pintarse).observe(raiz, { attributeFilter: ['data-tema'] });

  const mostrar = (yaFormada: boolean) => { if (roto) return; lienzo.hidden = false; enviar({ t: 'ver', si: true, formada: yaFormada }); };
  const seguirCamara = () => { if (lienzo.hidden) return; const { theta, phi, radius } = visor.getCameraOrbit(); enviar({ t: 'camara', c: { theta, phi, radio: radius } satisfies Camara }); };
  visor.addEventListener('camera-change', seguirCamara);

  let motor = 0;
  if (alLlegar) {
    mostrar(false);
    // Mientras llega el motor 3D no hay avance que medir: la forma apenas empieza a insinuarse.
    let v = 0; motor = window.setInterval(() => { v += (.14 - v) * .08; enviar({ t: 'avance', v }); }, 100);
  }
  visor.addEventListener('progress', (e) => { clearInterval(motor); // tras la descarga falta procesar el modelo: la tapa espera a que este listo
    enviar({ t: 'avance', v: .14 + .41 * (e as unknown as CustomEvent<{ totalProgress: number }>).detail.totalProgress }); });
  visor.addEventListener('error', () => { clearInterval(motor); delete app.dataset.formando; enviar({ t: 'ver', si: false }); });

  // Si abren el AR a mitad de la animacion, la pagina no cambia hasta que vuelvan: en iPhone eso puede cerrarlo.
  let enAR = Promise.resolve();
  app.querySelector('#verar')!.addEventListener('click', () => {
    if (app.dataset.formando === undefined) return;
    enAR = new Promise((r) => {
      app.addEventListener('ar-fin', () => r(), { once: true });
      visor.addEventListener('ar-status', (e) => { if ((e as CustomEvent<{ status: string }>).detail.status === 'session-started') { formada(); r(); } });
    });
  });

  // Cambio de color: solo si tarda, para que no parpadee cuando ya estaba descargado.
  let espera = 0;
  new MutationObserver(() => {
    clearTimeout(espera);
    if (app.dataset.formando !== undefined) return;
    if (app.classList.contains('cambiando')) espera = window.setTimeout(() => { mostrar(true); seguirCamara(); }, 250);
    else enviar({ t: 'ver', si: false });
  }).observe(app, { attributeFilter: ['class'] });

  return {
    async completar() {
      clearInterval(motor);
      if (app.dataset.formando === undefined) return;
      const lista = new Promise<void>((r) => { formada = r; setTimeout(r, 7000); }); // tope por si el hilo no responde
      enviar({ t: 'listo' }); await lista; await enAR;
      delete app.dataset.formando; enviar({ t: 'ver', si: false }); // los puntos se disuelven sobre el envase
    },
  };
}
