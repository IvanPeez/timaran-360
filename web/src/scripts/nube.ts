/** Dibujo del cargador: una esfera de puntos recorrida por ondas de luz que se convierte en la silueta del envase,
 *  de la base a la tapa, segun avanza la descarga. Usa la misma camara que el visor: al terminar, los puntos caen
 *  sobre el envase real. Corre en un hilo aparte (nube.hilo.ts) para no trabarse mientras se procesa el modelo. */
export interface Camara { theta: number; phi: number; radio: number }
export interface Inicio { puntos: string; alto: number; objetivo: number; campo: number; proporcion: number; camara: Camara; formada?: boolean }
export type Mensaje =
  | { t: 'inicio'; d: Inicio; lienzo?: OffscreenCanvas }
  | { t: 'tamano'; w: number; h: number; dpr: number }
  | { t: 'colores'; tinta: string; brillo: string; vidrio: string }
  | { t: 'avance'; v: number } | { t: 'listo' } | { t: 'camara'; c: Camara } | { t: 'ver'; si: boolean; formada?: boolean };

// Ritmo: la esfera se ve sola un momento y el envase tarda al menos 2,8 s en formarse, aunque ya este descargado.
const ESFERA = .7, FORMAR = 2.8;
const TONOS = 10, suave = (x: number) => { const t = Math.min(Math.max(x, 0), 1); return t * t * (3 - 2 * t); };

export function crearNube(lienzo: HTMLCanvasElement | OffscreenCanvas, avisar: (que: 'formada' | 'oculta') => void) {
  const g = lienzo.getContext('2d') as CanvasRenderingContext2D;
  let d: Inicio, n = 0, env = new Float32Array(), esf = new Float32Array(), azar = new Float32Array();
  let W = 0, H = 0, dpr = 1, tinta = '#000', brillo = '#000', vidrio = '#fff', camara: Camara;
  let meta = 0, forma = 0, listo = false, avisada = false, visible = 0, ver = false, cuadro = 0, antes = 0, t = 0, paso = 0;

  function preparar(x: Inicio) {
    d = x; camara = x.camara;
    const b = atob(x.puntos); n = b.length / 3; env = new Float32Array(n * 3); esf = new Float32Array(n * 3); azar = new Float32Array(n);
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) env[i * 3 + k] = (b.charCodeAt(i * 3 + k) / 255 - (k === 1 ? 0 : .5)) * x.alto;
    // Esfera de espiral aurea. Cada punto del envase recibe uno de su misma altura y direccion: los caminos no se cruzan.
    const r = x.alto * .36, franja = 26;
    for (let a = 0; a < n; a += franja) {
      const m = Math.min(franja, n - a), dir = (p: Float32Array, i: number) => Math.atan2(p[i * 3 + 2], p[i * 3]);
      const dest = Array.from({ length: m }, (_, i) => a + i).sort((i, j) => dir(env, i) - dir(env, j));
      const giro = Array.from({ length: m }, (_, i) => { const q = a + i, y = -1 + 2 * (q + .5) / n, l = Math.sqrt(1 - y * y), v = ((q * 2.399963 + Math.PI) % (2 * Math.PI)) - Math.PI; return [v, l * Math.cos(v) * r, x.objetivo + y * r, l * Math.sin(v) * r]; }).sort((i, j) => i[0] - j[0]);
      dest.forEach((q, i) => { esf.set(giro[i].slice(1), q * 3); azar[q] = ((q * 7919) % 101) / 101; });
    }
  }

  function pintar(ahora: number) {
    const dt = Math.min((ahora - antes) / 1000, .05); antes = ahora; t += dt;
    const falta = (listo ? 1 : meta) - forma, ritmo = t < ESFERA ? 0 : Math.min(Math.max(falta * 2.2, listo ? .15 : 0), 1 / FORMAR);
    paso += (ritmo - paso) * (1 - Math.exp(-dt * 6)); forma = Math.min(1, forma + paso * dt); // arranca y frena suave
    visible += Math.sign((ver ? 1 : 0) - visible) * Math.min(Math.abs((ver ? 1 : 0) - visible), dt / (ver ? .45 : .6));
    lienzo.width === W || (lienzo.width = W); lienzo.height === H || (lienzo.height = H);
    g.clearRect(0, 0, W, H);

    const s = Math.min(H, W / d.proporcion) / 2 / Math.tan(d.campo * Math.PI / 360);
    const st = Math.sin(camara.theta), ct = Math.cos(camara.theta), sp = Math.sin(camara.phi), cp = Math.cos(camara.phi);
    const c = Math.cos(t * .35), z = Math.sin(t * .35), r = d.alto * .36, limite = 1.6 * forma - .3 * (1 - forma);

    // Cuerpo de vidrio de la esfera: casi nada en el centro y luz en el borde. Se va cuando el envase toma forma.
    const cuerpo = (1 - suave(forma * 2.2)) * visible;
    if (cuerpo > .01) {
      const R = r / camara.radio * s * 1.08, luz = g.createRadialGradient(W / 2 - R * .12, H / 2 - R * .16, R * .5, W / 2, H / 2, R);
      luz.addColorStop(0, `${vidrio}00`); luz.addColorStop(.7, `${vidrio}26`); luz.addColorStop(.97, `${vidrio}ff`); luz.addColorStop(1, `${vidrio}00`);
      g.globalAlpha = cuerpo * .5; g.fillStyle = luz; g.beginPath(); g.arc(W / 2, H / 2, R, 0, 7); g.fill();
    }

    const trazos: Path2D[][] = [0, 1].map(() => Array.from({ length: TONOS }, () => new Path2D()));
    for (let i = 0; i < n; i++) {
      const k = i * 3, h = i / n, e = suave((limite - h) / .6 + azar[i] * .12 * (forma < 1 ? 1 : 0)), q = 1 - e;
      const sx = esf[k] * c - esf[k + 2] * z, sz = esf[k] * z + esf[k + 2] * c, aire = Math.sin(e * Math.PI) * .22; // a mitad de camino se abren un poco
      const x = (sx * q + env[k] * e) * (1 + aire), y = esf[k + 1] * q + env[k + 1] * e - d.objetivo, w = (sz * q + env[k + 2] * e) * (1 + aire);
      const frente = w * ct + x * st, X = x * ct - w * st, Y = y * sp - frente * cp, Z = y * cp + frente * sp; // Z: hacia la camara
      const f = s / (camara.radio - Z), px = W / 2 + X * f, py = H / 2 - Y * f;
      const cerca = Math.min(Math.max(Z / (d.alto * .72) + .5, 0), 1);
      // Ondas: en la esfera, anillos que nacen al frente; en el envase, una luz que sube.
      const anillo = Math.acos(Math.max(-1, Math.min(1, Z / r))), onda = Math.max(0, Math.sin((anillo * q + (1 - h) * 3.2 * e) * 3.1 - t * 3.1)) ** 2;
      const borde = q * (1 - Math.min(1, Math.abs(Z) / r)) ** 3;
      const a = Math.min(1, .16 + cerca * .34 + onda * .5 * (.35 + cerca * .65) + borde * .3) * visible;
      const lado = (.65 + cerca * .5 + onda * 1) * dpr * Math.min(1.25, .8 + H / dpr / 2400);
      const p = trazos[onda > .35 ? 1 : 0][Math.min(TONOS - 1, a * TONOS | 0)];
      p.moveTo(px + lado, py); p.arc(px, py, lado, 0, 7);
    }
    trazos.forEach((tonos, i) => { g.fillStyle = i ? brillo : tinta; tonos.forEach((p, j) => { g.globalAlpha = (j + .5) / TONOS; g.fill(p); }); });

    if (listo && forma >= .985 && !avisada) { avisada = true; avisar('formada'); }
    if (!ver && !visible) { cuadro = 0; g.clearRect(0, 0, W, H); return avisar('oculta'); }
    cuadro = requestAnimationFrame(pintar);
  }
  const andar = () => { if (!cuadro && d && W) { antes = performance.now(); cuadro = requestAnimationFrame(pintar); } };

  return (m: Mensaje) => {
    if (m.t === 'inicio') preparar(m.d);
    else if (m.t === 'tamano') { W = Math.round(m.w * m.dpr); H = Math.round(m.h * m.dpr); dpr = m.dpr; }
    else if (m.t === 'colores') { tinta = m.tinta; brillo = m.brillo; vidrio = m.vidrio; }
    else if (m.t === 'avance') meta = Math.max(meta, m.v);
    else if (m.t === 'listo') listo = true;
    else if (m.t === 'camara') camara = m.c;
    else { ver = m.si; if (m.formada) { forma = meta = 1; paso = 0; listo = avisada = true; } if (ver) andar(); }
  };
}
