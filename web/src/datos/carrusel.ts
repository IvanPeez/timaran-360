/** Sitio de cada pieza del carrusel segun su distancia al centro: de frente en el medio y girada hacia atras a los lados.
 *  Lo usan el .astro (primer dibujo) y scripts/carrusel.ts (movimiento), para que no salte al cargar. */
const tope = (v: number, a: number, b: number) => Math.min(Math.max(v, a), b);
export function lugar(i: number, pos: number, n: number) {
  let d = i - pos;
  if (n > 2) { d = ((d % n) + n) % n; if (d > n / 2) d -= n; } // da la vuelta: siempre hay vecinas a ambos lados
  const a = Math.abs(d), lado = Math.sign(d);
  const x = lado * (Math.min(a, 1) * 1.04 + Math.max(a - 1, 0) * .76), giro = -lado * (Math.min(a, 1) * 52 + tope(a - 1, 0, 1) * 12);
  const borde = n > 2 ? tope((Math.min(n / 2, 2.6) - a) / .6, 0, 1) : 1; // la que da la vuelta lo hace invisible
  return {
    transform: `translate3d(calc(var(--lado) * ${x.toFixed(3)}), 0, calc(var(--lado) * ${(-.27 * a).toFixed(3)})) rotateY(${giro.toFixed(2)}deg) scale(${(1 - .1 * a).toFixed(3)})`,
    opacity: ((1 - .16 * a) * borde).toFixed(3),
    zIndex: String(50 - Math.round(a * 10)),
    toca: borde > .5,
  };
}
export const estilo = (i: number, pos: number, n: number) => { const l = lugar(i, pos, n); return `transform:${l.transform};opacity:${l.opacity};z-index:${l.zIndex}${l.toca ? '' : ';pointer-events:none'}`; };
