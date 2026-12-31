/** Boton "Ver en mi espacio": el envase queda fijo y a tamano real, con colores y medidas dentro del AR.
 *  iPhone: Quick Look abre un archivo con todos los colores y un panel 3D que se toca (herramientas/panel-ar.mjs).
 *  Android: AR en la propia pagina (WebXR) con nuestra tarjeta encima; el visor solo muestra lo que tiene dentro,
 *  asi que la tarjeta entra en el mientras dura. Si no abre, el visor intenta con la app de Google (Scene Viewer). */
import type { ModelViewerElement } from '@google/model-viewer';
import base from '../datos/camara.json';
import { camaraDe } from '../datos/encuadrar';
import { anclarEnMesa } from './anclar';
import { mostrarEscala } from './escala';

const REAL = 'Fijo y a tamaño real. Arrástralo para moverlo; con dos dedos lo giras o cambias su tamaño.';

/** Tamano actual en el AR, en porcentaje del real. El visor no lo publica: se lee de su escena interna. */
function leerEscala(visor: HTMLElement) {
  const clave = Object.getOwnPropertySymbols(visor).find((s) => s.description === 'scene');
  const escena = clave && (visor as unknown as Record<symbol, { scenePivot?: { scale: { x: number } } }>)[clave];
  return Math.round((escena?.scenePivot?.scale.x ?? 1) * 100);
}

export function iniciarAR(app: HTMLElement) {
  const visor = app.querySelector<HTMLElement>('#visor')!, tarjeta = app.querySelector<HTMLElement>('.tarjeta')!;
  const guia = app.querySelector<HTMLElement>('#guia-ar')!, sitio = document.createComment('tarjeta');
  const rotulo = app.querySelector<HTMLElement>('#escala')!, sitioRotulo = document.createComment('escala');
  const tapa = app.querySelector<HTMLElement>('#tapa'), sitioTapa = document.createComment('tapa'); // solo si se quita
  let reloj = 0, previo = 100, buscando = 0;

  const mv = visor as ModelViewerElement, mensaje = app.querySelector<HTMLElement>('#mensaje-camara')!;
  const boton = app.querySelector<HTMLButtonElement>('#verar')!, android = /Android/.test(navigator.userAgent);
  const xr = (navigator as { xr?: { requestSession(...a: unknown[]): Promise<unknown> } }).xr;
  const iphone = !android && (/iPhone|iPad/.test(navigator.userAgent) || document.createElement('a').relList.supports('ar'));
  const panelIphone = () => {
    const d = JSON.parse(app.dataset.visor!) as { modelos: string; colores: { id: string }[] };
    const pedido = new URLSearchParams(location.search).get('color');
    return `${d.modelos}panel/${(d.colores.find((c) => c.id === pedido) ?? d.colores[0]).id}${app.dataset.sinTapa === undefined ? '' : '_sin-tapa'}.usdz`;
  };
  /** iPhone, si tocan antes de que cargue el 3D: Quick Look se abre con un enlace comun que lleve una imagen. */
  const abrirDirecto = () => { const a = document.createElement('a'); a.rel = 'ar'; a.href = panelIphone(); a.append(document.createElement('img')); a.click(); };
  let motivo = '', abierta = false, pidiendo = false;
  if (xr?.requestSession) {
    const pedir = xr.requestSession.bind(xr);
    xr.requestSession = async (...a) => {
      const o = a[1] as { optionalFeatures?: string[] } | undefined; // las anclas mantienen el envase en su sitio (anclar.ts)
      if (a[0] === 'immersive-ar' && o) a[1] = { ...o, optionalFeatures: [...(o.optionalFeatures ?? []), 'anchors'] };
      pidiendo = true;
      try { const s = await pedir(...a); motivo = 'se cerró al empezar'; return s; } catch (e) { motivo = `${(e as Error).name}: ${(e as Error).message}`; throw e; } finally { pidiendo = false; }
    };
  }
  // Android necesita el modelo cargado para abrir; hasta entonces el boton lo dice.
  const texto = boton.querySelector('span')!, rotuloBoton = texto.textContent!;
  if (android) {
    visor.addEventListener('load', () => { if (!anclarEnMesa(visor)) console.warn('AR: el visor cambio por dentro, no se pudo anclar'); }, { once: true });
    boton.disabled = true; texto.textContent = 'Preparando…';
    const lista = () => { boton.disabled = false; texto.textContent = rotuloBoton; };
    visor.addEventListener('load', lista, { once: true }); visor.addEventListener('error', lista, { once: true });
  }
  const fin = () => app.dispatchEvent(new Event('ar-fin'));
  /** iPhone no avisa siempre que se cerro el AR. Sirve cualquiera de estas senales: la pagina vuelve a verse o a tener el foco,
   *  los cuadros se reanudan tras una pausa larga, o la persona toca la pagina. */
  let dejar = () => {};
  const esperarVuelta = () => {
    dejar();
    let cuadro = 0, antes = performance.now(); const inicio = antes;
    const volver = () => { if (document.hidden || performance.now() - inicio < 1500) return; dejar(); fin(); };
    const mirar = (t: number) => { const pausa = t - antes; antes = t; if (pausa > 1500) return volver(); cuadro = requestAnimationFrame(mirar); };
    cuadro = requestAnimationFrame(mirar);
    document.addEventListener('visibilitychange', volver);
    for (const e of ['focus', 'pageshow', 'pointerdown']) addEventListener(e, volver);
    dejar = () => {
      cancelAnimationFrame(cuadro); document.removeEventListener('visibilitychange', volver);
      for (const e of ['focus', 'pageshow', 'pointerdown']) removeEventListener(e, volver);
    };
  };
  boton.addEventListener('click', () => {
    mensaje.hidden = true; motivo = ''; abierta = false;
    if (iphone) esperarVuelta();
    if (mv.loaded && mv.canActivateAR) mv.activateAR();
    else if (iphone) abrirDirecto();
    if (!android) return;
    const toque = performance.now(); let fallo = 0;
    // Si en unos segundos no abrio ni nuestro AR ni la app de Google, casi siempre falta el servicio de RA.
    const salir = () => { if (document.hidden) { abierta = true; fin(); } };
    document.addEventListener('visibilitychange', salir);
    const revisar = () => {
      if (abierta) return void document.removeEventListener('visibilitychange', salir);
      // Se espera mientras el telefono pide un permiso, y 2 s mas tras un fallo por si abre la app de Google.
      if (motivo && !pidiendo) fallo ||= performance.now();
      if (pidiendo || (fallo ? performance.now() - fallo < 2000 : performance.now() - toque < 5000)) return void setTimeout(revisar, 250);
      document.removeEventListener('visibilitychange', salir);
      fin();
      const enlace = document.createElement('a');
      enlace.href = 'https://play.google.com/store/apps/details?id=com.google.ar.core'; enlace.textContent = 'Comprobarlo en Play Store';
      // Chrome dice "compatible" en algunos equipos que Google no admite: solo se sabe al intentarlo.
      mensaje.replaceChildren(motivo.startsWith('NotSupportedError')
        ? 'Este celular no admite realidad aumentada, o le falta el servicio de Google. Aquí puedes girar y acercar el envase.'
        : 'No se pudo abrir la realidad aumentada. Revisa que Servicios de Google Play para RA esté instalado y vuelve a intentar.', enlace);
      if (motivo) console.warn('AR:', motivo);
      mensaje.hidden = false;
    };
    revisar();
  });

  // El aviso tapa parte del envase: se quita al tocarlo o al seguir usando el visor.
  for (const e of [visor, mensaje]) e.addEventListener('pointerdown', (ev) => { if (!(ev.target as HTMLElement).closest('a')) mensaje.hidden = true; });

  // iPhone: el archivo se descarga mientras la persona mira el envase, para que el AR abra antes.
  if (iphone) {
    let espera = 0, enCurso = '', bajada: AbortController | undefined; const listos = new Set<string>();
    const adelantar = (pausa = 1500) => {
      clearTimeout(espera);
      espera = window.setTimeout(async () => {
        const ruta = panelIphone();
        if (listos.has(ruta) || ruta === enCurso) return;
        bajada?.abort(); enCurso = ruta; bajada = new AbortController();
        try { await (await fetch(ruta, { signal: bajada.signal, priority: 'low' } as RequestInit)).arrayBuffer(); listos.add(ruta); } catch { /* se descargara al abrir el AR */ } finally { if (enCurso === ruta) enCurso = ''; }
      }, pausa);
    };
    if (app.dataset.entrada !== undefined) adelantar(0); // desde el catalogo, el AR es lo primero
    let primera = true; // al probar varios colores solo se descarga el ultimo
    app.addEventListener('tapa', () => adelantar());
    visor.addEventListener('load', () => { adelantar(primera ? 1500 : 4000); primera = false; });
  }

  // En el AR la pagina no recibe cuadros de animacion: se consulta con un reloj.
  const vigilar = () => {
    const p = leerEscala(visor);
    if (p === previo) return;
    previo = p; mostrarEscala(rotulo, p); visor.dispatchEvent(new CustomEvent('ar-escala', { detail: p }));
    guia.textContent = p === 100 ? REAL : `Está al ${p} % de su tamaño real. Cerca del 100 % se ajusta solo.`;
  };

  /** Al salir del AR el visor pierde el encuadre y el envase queda corrido: se vuelve a pedir. */
  const encuadrar = async () => {
    const v = visor as ModelViewerElement;
    v.cameraTarget = 'auto auto auto'; await v.updateComplete;
    v.cameraTarget = camaraDe(base, JSON.parse(app.dataset.visor!).medidas.alto).objetivo; await v.updateComplete;
    v.jumpCameraToGoal();
  };
  visor.addEventListener('ar-status', (e) => {
    const { status } = (e as CustomEvent<{ status: string }>).detail;
    if (status === 'not-presenting') requestAnimationFrame(encuadrar);
    if (status === 'session-started') {
      abierta = true;
      app.querySelector<HTMLElement>('[role=tab]')!.click(); // la primera: Colores, o Medidas si hay un solo color
      guia.textContent = 'Mira la mesa desde arriba y mueve el celular despacio hacia los lados.';
      buscando = window.setTimeout(() => { guia.textContent = 'Aún no veo la mesa. Sube un poco el celular, apunta hacia abajo y busca una parte con objetos o textura.'; }, 8000);
      tarjeta.before(sitio); tarjeta.dataset.ar = '';
      tarjeta.classList.add('interactive'); // tocar la tarjeta no mueve el envase
      rotulo.before(sitioRotulo);
      visor.append(tarjeta, rotulo);
      if (tapa) { tapa.before(sitioTapa); tapa.dataset.ar = ''; tapa.classList.add('interactive'); visor.append(tapa); }
      previo = 100; clearInterval(reloj); reloj = window.setInterval(vigilar, 80);
    } else if (status === 'object-placed') {
      clearTimeout(buscando);
      if (previo === 100) guia.textContent = REAL; // tambien avisa al soltarlo despues de moverlo
    } else if (sitio.isConnected) { // termino o fallo: la tarjeta vuelve a su lugar
      delete tarjeta.dataset.ar; tarjeta.classList.remove('interactive');
      clearInterval(reloj); clearTimeout(buscando);
      sitio.replaceWith(tarjeta); sitioRotulo.replaceWith(rotulo);
      if (tapa) { delete tapa.dataset.ar; tapa.classList.remove('interactive'); sitioTapa.replaceWith(tapa); }
    }
  });
}
