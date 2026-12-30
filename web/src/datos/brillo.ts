/** Luz que un color da al vidrio: su muestra mas viva. Los negros, cristales y humo usan una luz neutra. */
const viveza = (h: string) => { const c = [1, 3, 5].map((k) => parseInt(h.slice(k, k + 2), 16)); return Math.max(...c) - Math.min(...c); };
export const brillo = (muestra: readonly string[]) => { const mejor = [...muestra].sort((a, b) => viveza(b) - viveza(a))[0]; return viveza(mejor) > 40 ? mejor : 'var(--loseta-neutra)'; };
