/** Sigue la textura que ve la camara. Compara cada cuadro con uno de referencia y dice cuanto se corrio la imagen
 *  respecto a lo que esperaba el giroscopio. La imagen se procesa en el equipo: no se guarda ni se envia. */
const LARGO = 320;  // lado largo de la copia reducida, en pixeles
const R = 8;        // medio lado de cada parche
const BUSCA = 8;    // hasta donde se busca cada parche

export interface Punto { x: number; y: number }
interface Parche<T> extends Punto { datos: Float32Array; energia: number; dato: T }

export function crearRastro<T>(video: HTMLVideoElement) {
  const lienzo = document.createElement('canvas'), ctx = lienzo.getContext('2d', { willReadFrequently: true })!;
  let W = 0, H = 0, s = 1, gris = new Float32Array(0), parches: Parche<T>[] = [];

  /** Copia reducida de lo que se ve en pantalla, en grises. */
  function capturar(w: number, h: number) {
    s = Math.max(w, h) / LARGO;
    const ancho = Math.round(w / s), alto = Math.round(h / s);
    if (ancho !== W || alto !== H) { W = lienzo.width = ancho; H = lienzo.height = alto; gris = new Float32Array(W * H); parches = []; }
    const vw = video.videoWidth, vh = video.videoHeight, e = Math.max(w / vw, h / vh); // object-fit: cover
    ctx.drawImage(video, (vw - w / e) / 2, (vh - h / e) / 2, w / e, h / e, 0, 0, W, H);
    const d = ctx.getImageData(0, 0, W, H).data;
    for (let i = 0, j = 0; i < gris.length; i++, j += 4) gris[i] = d[j] * .3 + d[j + 1] * .59 + d[j + 2] * .11;
  }
  const cabe = (x: number, y: number) => x >= R && y >= R && x < W - R && y < H - R;
  function media(x: number, y: number) {
    let m = 0;
    for (let j = -R; j <= R; j++) for (let i = -R, k = (y + j) * W + x - R; i <= R; i++, k++) m += gris[k];
    return m / (2 * R + 1) ** 2;
  }
  function costo(p: Parche<T>, x: number, y: number) {
    if (!cabe(x, y)) return Infinity;
    const m = media(x, y); let c = 0, n = 0;
    for (let j = -R; j <= R; j++) for (let i = -R, k = (y + j) * W + x - R; i <= R; i++, k++) { const d = gris[k] - m - p.datos[n++]; c += d * d; }
    return c;
  }
  /** Elige parches con textura alrededor de un punto de la pantalla (medido desde su centro). */
  function referencia(c: Punto, dato: (p: Punto) => T) {
    parches = [];
    for (let fy = -2; fy <= 2; fy++) for (let fx = -2; fx <= 2; fx++) {
      const x = Math.round(W / 2 + c.x / s + fx * W * .17), y = Math.round(H / 2 + c.y / s + fy * W * .17);
      if (!cabe(x, y)) continue;
      const datos = new Float32Array((2 * R + 1) ** 2), m = media(x, y); let n = 0, energia = 0;
      for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) { const d = gris[(y + j) * W + x + i] - m; datos[n++] = d; energia += d * d; }
      if (energia / n < 20) continue; // liso: no sirve para seguir
      const q = { x: (x - W / 2) * s, y: (y - H / 2) * s };
      parches.push({ ...q, datos, energia, dato: dato(q) });
    }
  }
  /** Corrimiento y cambio de tamano de la imagen en el punto dado, en pixeles de pantalla. null: no hay certeza. */
  function medir(c: Punto, prever: (dato: T) => Punto | null, previo: Punto & { e: number }) {
    const hallados: { x: number; y: number; dx: number; dy: number }[] = [];
    for (const p of parches) {
      const q = prever(p.dato); if (!q) continue;
      const ex = W / 2 + (q.x + previo.x + (q.x - c.x) * previo.e) / s, ey = H / 2 + (q.y + previo.y + (q.y - c.y) * previo.e) / s;
      let mx = Math.round(ex), my = Math.round(ey), mejor = Infinity;
      const x0 = mx, y0 = my;
      for (let j = -BUSCA; j <= BUSCA; j += 2) for (let i = -BUSCA; i <= BUSCA; i += 2) { const k = costo(p, x0 + i, y0 + j); if (k < mejor) { mejor = k; mx = x0 + i; my = y0 + j; } }
      for (let v = 0; v < 2; v++) { const x1 = mx, y1 = my; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const k = costo(p, x1 + i, y1 + j); if (k < mejor) { mejor = k; mx = x1 + i; my = y1 + j; } } }
      if (mejor > p.energia * .35 || Math.abs(mx - x0) > BUSCA || Math.abs(my - y0) > BUSCA) continue;
      const fino = (a: number, b: number) => { const d = a + b - 2 * mejor; return isFinite(d) && d > 0 ? (a - b) / (2 * d) : 0; }; // fraccion de pixel
      const x = mx + fino(costo(p, mx - 1, my), costo(p, mx + 1, my)), y = my + fino(costo(p, mx, my - 1), costo(p, mx, my + 1));
      hallados.push({ x: q.x - c.x, y: q.y - c.y, dx: (x - W / 2) * s - q.x, dy: (y - H / 2) * s - q.y });
    }
    if (hallados.length < 4) return null;
    // Los parches que no se mueven con el resto (una mano, un reflejo) se descartan.
    const mitad = (v: number[]) => v.sort((a, b) => a - b)[v.length >> 1];
    const mdx = mitad(hallados.map((h) => h.dx - h.x * previo.e)), mdy = mitad(hallados.map((h) => h.dy - h.y * previo.e));
    const buenos = hallados.filter((h) => Math.hypot(h.dx - h.x * previo.e - mdx, h.dy - h.y * previo.e - mdy) < 3 * s);
    if (buenos.length < 4 || buenos.length < hallados.length / 2) return null;
    const n = buenos.length, prom = (f: (h: typeof buenos[0]) => number) => buenos.reduce((a, h) => a + f(h), 0) / n;
    const ax = prom((h) => h.x), ay = prom((h) => h.y), bx = prom((h) => h.dx), by = prom((h) => h.dy);
    const reparto = prom((h) => (h.x - ax) ** 2 + (h.y - ay) ** 2);
    const e = reparto > (20 * s) ** 2 ? prom((h) => (h.x - ax) * (h.dx - bx) + (h.y - ay) * (h.dy - by)) / reparto : 0;
    return { x: bx - e * ax, y: by - e * ay, e, seguros: n / parches.length };
  }
  return { capturar, referencia, medir, hay: () => parches.length >= 4 };
}
