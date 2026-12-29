let reloj = 0;
/** Muestra el porcentaje sobre el envase; se va solo cuando deja de cambiar. */
export function mostrarEscala(rotulo: HTMLElement, porcentaje: number) {
  rotulo.textContent = `${porcentaje} %`; rotulo.classList.remove('tenue');
  clearTimeout(reloj); reloj = window.setTimeout(() => rotulo.classList.add('tenue'), 900);
}
