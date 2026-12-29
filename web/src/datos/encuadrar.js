const REFERENCIA = 110; // mm. Altura del envase con que se ajusto camara.json

/** La camara de camara.json, llevada a la altura de cada envase: todos se ven igual de grandes y centrados.
 *  La usan la pagina y herramientas/miniaturas.mjs.
 *  @template {Record<string, string | number>} T
 *  @param {T} camara
 *  @param {number} alto mm
 *  @returns {T} */
export function camaraDe(camara, alto) {
  const metros = (/** @type {string} */ t) => t.replace(/([\d.]+)m\b/g, (_, n) => `${+(n * alto / REFERENCIA).toFixed(4)}m`);
  return /** @type {T} */ (Object.fromEntries(Object.entries(camara).map(([k, v]) => [k, typeof v === 'string' ? metros(v) : v])));
}
