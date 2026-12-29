/** Boton de modo claro u oscuro. El modo inicial lo pone Base.astro antes de pintar. */
export function iniciarTema(boton: HTMLButtonElement) {
  const raiz = document.documentElement;
  const barra = document.querySelector<HTMLMetaElement>('meta[name=theme-color]');
  const aplicar = (tema: string) => {
    raiz.dataset.tema = tema;
    boton.setAttribute('aria-label', `Cambiar a modo ${tema === 'claro' ? 'oscuro' : 'claro'}`);
    if (barra) barra.content = getComputedStyle(raiz).getPropertyValue('--color-bg').trim();
  };
  aplicar(raiz.dataset.tema!);
  boton.addEventListener('click', () => {
    const tema = raiz.dataset.tema === 'claro' ? 'oscuro' : 'claro';
    aplicar(tema);
    try { localStorage.setItem('modo', tema); } catch { /* sin almacenamiento: dura lo que la pagina */ }
  });
}
