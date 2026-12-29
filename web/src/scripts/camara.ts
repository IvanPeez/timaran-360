/** Modo camara (prototipo): la camara trasera reemplaza al cuarto y el envase queda encima.
 *  No reconoce la mesa ni la escala. Con "Fijar aqui" (fijar.ts) se queda en su punto al girar el celular. La imagen no se graba ni sale del equipo. */
const IPHONE = /iPhone|iPad/.test(navigator.userAgent);
const MENSAJES: Record<string, string> = {
  NotAllowedError: IPHONE
    ? 'La cámara está bloqueada. Actívala en Ajustes del iPhone, en la sección de tu navegador, y recarga la página.'
    : 'La cámara está bloqueada. Toca el ícono junto a la dirección, entra a Permisos y permite la cámara. Si no aparece, dale permiso al navegador en los ajustes del teléfono.',
  NotFoundError: 'No encontramos una cámara en este equipo.',
  NotReadableError: 'Otra aplicación está usando la cámara. Ciérrala y vuelve a intentar.',
};

export function iniciarCamara(app: HTMLElement) {
  const boton = app.querySelector<HTMLButtonElement>('#usar-camara')!;
  const video = app.querySelector<HTMLVideoElement>('#camara')!;
  const mensaje = app.querySelector<HTMLElement>('#mensaje-camara')!;
  let reloj = 0;
  const avisar = (texto: string) => {
    clearTimeout(reloj); mensaje.textContent = texto; mensaje.hidden = !texto;
    if (texto) reloj = window.setTimeout(() => { mensaje.hidden = true; }, 12000);
  };
  // Retirado de la vista el 28-12-2026: sobre un video el envase no puede quedar fijo del todo. Se abre con ?camara=1
  if (!new URLSearchParams(location.search).has('camara')) return;
  boton.hidden = false;
  if (!navigator.mediaDevices?.getUserMedia) {
    boton.addEventListener('click', () => avisar(isSecureContext
      ? `Este navegador no permite usar la cámara. Abre la página en ${IPHONE ? 'Safari' : 'Chrome'}.` // enlace abierto dentro de otra aplicacion
      : 'La cámara necesita una conexión segura. Abre la dirección que empieza por https.'));
    return;
  }

  const pedir = (video: MediaTrackConstraints) => navigator.mediaDevices.getUserMedia({ audio: false, video });
  let quiere = false, pidiendo = false, turno = 0, flujo: MediaStream | null = null;
  const soltar = () => {
    turno++; // si el permiso llega tarde, ya no enciende nada
    flujo?.getTracks().forEach((t) => t.stop());
    flujo = null; video.srcObject = null;
  };
  function apagar() {
    quiere = false; soltar();
    delete app.dataset.camara;
    boton.setAttribute('aria-label', 'Ver sobre la cámara');
  }
  async function encender() {
    quiere = true; avisar(''); soltar();
    const mio = turno;
    boton.setAttribute('aria-label', 'Cerrar la cámara');
    try {
      pidiendo = true;
      const nuevo = await pedir({ facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 } })
        .catch((e) => { if (e.name === 'NotAllowedError' || e.name === 'NotFoundError') throw e; return pedir({ facingMode: 'environment' }); }) // equipos que rechazan el tamano pedido
        .finally(() => { pidiendo = false; });
      if (mio !== turno) return nuevo.getTracks().forEach((t) => t.stop());
      flujo = nuevo;
      nuevo.getVideoTracks()[0].addEventListener('ended', () => { if (flujo === nuevo) apagar(); });
      video.srcObject = nuevo;
      app.dataset.camara = ''; // antes de reproducir: Safari no inicia un video que no se ve
      await video.play().catch((e) => { throw new Error(`video: ${e.name}`); }); // no es un problema de permiso
      if (mio === turno) app.dispatchEvent(new Event('camara-lista'));
    } catch (e) {
      if (mio !== turno) return;
      apagar();
      avisar(MENSAJES[(e as DOMException).name] ?? 'No se pudo abrir la cámara. Vuelve a intentar.');
    }
  }
  boton.addEventListener('click', () => { if (quiere) apagar(); else encender(); });
  // Con la pagina oculta la camara se apaga, y vuelve al regresar.
  // Mientras se pide permiso no se toca nada: la ventana del sistema tambien oculta la pagina.
  document.addEventListener('visibilitychange', () => { if (!quiere || pidiendo) return; if (document.hidden) soltar(); else encender(); });
  addEventListener('pagehide', apagar);
  app.querySelector('#verar')!.addEventListener('click', apagar, { capture: true }); // el AR necesita la camara libre
}
