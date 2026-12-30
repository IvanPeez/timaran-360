/** Entrada desde el catalogo (/ar/<envase>/): solo el envase y "Ver en mi espacio".
 *  Ningun telefono deja abrir la camara sin un toque, asi que ese toque es lo unico que se pide.
 *  Mientras el AR se abre la pagina no cambia nada, ni su direccion: en iPhone eso puede cancelarlo.
 *  El visor completo llega cuando la persona vuelve del AR (evento ar-fin, de ar.ts). */
export function iniciarEntrada(app: HTMLElement) {
  if (app.dataset.entrada === undefined) return;
  const enlace = app.querySelector<HTMLAnchorElement>('#ver3d')!;
  const salir = () => {
    if (app.dataset.entrada === undefined) return;
    delete app.dataset.entrada;
    history.replaceState(null, '', enlace.pathname + location.search); // recargar o compartir lleva al visor
    app.dispatchEvent(new Event('entrada-fin'));
  };
  enlace.addEventListener('click', (e) => {
    e.preventDefault();
    const pasar = () => { salir(); app.querySelector<HTMLElement>('[role=tab]')!.focus({ preventScroll: true }); };
    // La tarjeta crece y llega la barra: un fundido evita el salto. Con movimiento reducido o sin soporte, cambia directo.
    if (!document.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) return pasar();
    document.documentElement.classList.add('seguido'); // el fundido ya presenta las piezas: no entran otra vez
    document.startViewTransition(pasar);
  });
  app.addEventListener('ar-fin', salir);
  app.querySelector('#visor')!.addEventListener('ar-status', (e) => { if ((e as CustomEvent).detail.status === 'session-started') salir(); });
  app.addEventListener('sin-ar', salir); // telefono sin AR o modelo que no cargo
}
