/** Entrada desde el catalogo (/ar/<envase>/): solo el envase y "Ver en mi mesa".
 *  Ningun telefono deja abrir la camara sin un toque, asi que ese toque es lo unico que se pide.
 *  El visor completo aparece detras del AR mientras este se abre: al cerrarlo, la persona ya esta en el. */
export function iniciarEntrada(app: HTMLElement) {
  if (app.dataset.entrada === undefined) return;
  const enlace = app.querySelector<HTMLAnchorElement>('#ver3d')!;
  const salir = () => {
    if (app.dataset.entrada === undefined) return;
    delete app.dataset.entrada;
    history.replaceState(null, '', enlace.pathname + location.search); // recargar o compartir lleva al visor
    app.dispatchEvent(new Event('entrada-fin'));
  };
  enlace.addEventListener('click', (e) => { e.preventDefault(); salir(); app.querySelector<HTMLElement>('#tab-colores')!.focus({ preventScroll: true }); });
  app.querySelector('#verar')!.addEventListener('click', () => setTimeout(salir, 1200));
  app.querySelector('#visor')!.addEventListener('ar-status', (e) => { if ((e as CustomEvent).detail.status === 'session-started') salir(); });
  app.addEventListener('sin-ar', salir); // telefono sin AR o modelo que no cargo
}
