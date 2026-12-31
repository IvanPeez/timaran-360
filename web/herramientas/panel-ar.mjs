/** npm run panel-ar: arma el AR de iPhone con panel propio (public/modelos/<id>/panel/<color>.usdz).
 *  Quick Look no admite la interfaz de la pagina, pero si objetos que se tocan. Cada archivo trae todos los colores,
 *  un panel junto al envase y las medidas; el nombre del archivo dice con que color abre.
 *  Si el envase trae alto_sin_tapa, el panel suma un interruptor para quitarla, y hay un archivo mas por color que abre sin ella.
 *  Parte de los .usdz de cada color, sin Blender. El formato es el de los "behaviors" de Apple para USDZ. */
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import sharp from 'sharp';
import { USDCParser } from 'three/examples/jsm/loaders/usd/USDCParser.js';

const WEB = fileURLToPath(new URL('..', import.meta.url)), DATOS = join(WEB, 'src/content/envases');
const SOLO = process.argv.slice(2);      // npm run panel-ar -- envase-08: solo ese
const LADO = 1280;                       // px de la textura de cada vidrio: van varias en un archivo. Con 1024 las aristas ya se ablandan
const ATLAS = 2048, PX = 10;             // imagen de los rotulos, a 10 px por mm
const PANEL = { w: 100, h: 42, y: 6, z: 58, giro: -75 }; // mm. Casi acostado frente al envase, para no taparlo
const GRANDE = { ...PANEL, h: 57, y: 5.5, z: 74, giro: -80 };  // con mas de 6 colores: dos filas de botones, un solo panel y el nombre de cada color aparte
const muchos = (e) => { if (e.colores.length > 14) throw new Error(`${e.nombre}: el panel admite 14 colores`); return e.colores.length > 6; };
const movil = (e) => { if (e.medidas_mm.alto_sin_tapa && (muchos(e) || e.colores.length < 2)) throw new Error(`${e.nombre}: el interruptor de la tapa cabe con 2 a 6 colores`); return !!e.medidas_mm.alto_sin_tapa; };
const chrome = [process.env.CHROME, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome'].find((r) => r && existsSync(r));
if (!chrome) throw new Error('No encontre Chrome ni Edge. Indica la ruta en la variable CHROME.');

/* ---------- leer y escribir USDZ (un zip sin comprimir, con los datos alineados a 64 bytes) ---------- */
function abrir(ruta) {
  const b = readFileSync(ruta), archivos = {};
  for (let i = 0; b.readUInt32LE(i) === 0x04034b50;) {
    const t = b.readUInt32LE(i + 18), n = b.readUInt16LE(i + 26), x = b.readUInt16LE(i + 28), d = i + 30 + n + x;
    archivos[b.toString('utf8', i + 30, i + 30 + n)] = b.subarray(d, d + t); i = d + t;
  }
  return archivos;
}
const CRC = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
const crc = (b) => { let c = ~0; for (const v of b) c = CRC[(c ^ v) & 255] ^ (c >>> 8); return ~c >>> 0; };
function cerrar(archivos) {
  const partes = [], indice = []; let pos = 0;
  for (const [nombre, datos] of archivos) {
    const n = Buffer.from(nombre), base = pos + 30 + n.length; let relleno = (64 - base % 64) % 64; if (relleno && relleno < 4) relleno += 64;
    const comun = Buffer.alloc(26); comun.writeUInt16LE(10, 0); comun.writeUInt16LE(0x21, 8); comun.writeUInt32LE(crc(datos), 10);
    comun.writeUInt32LE(datos.length, 14); comun.writeUInt32LE(datos.length, 18); comun.writeUInt16LE(n.length, 22);
    const extra = Buffer.alloc(relleno); if (relleno) { extra.writeUInt16LE(0x1986, 0); extra.writeUInt16LE(relleno - 4, 2); }
    const local = Buffer.from(comun); local.writeUInt16LE(relleno, 24);
    const central = Buffer.alloc(14); central.writeUInt32LE(pos, 10);
    indice.push(Buffer.from([0x50, 0x4b, 1, 2, 10, 0]), comun, central, n);
    partes.push(Buffer.from([0x50, 0x4b, 3, 4]), local, n, extra, datos); pos = base + relleno + datos.length;
  }
  const ind = Buffer.concat(indice), fin = Buffer.alloc(22); fin.writeUInt32LE(0x06054b50, 0);
  fin.writeUInt16LE(archivos.length, 8); fin.writeUInt16LE(archivos.length, 10); fin.writeUInt32LE(ind.length, 12); fin.writeUInt32LE(pos, 16);
  return Buffer.concat([...partes, ind, fin]);
}
/** Materiales de un modelo: { tapa: {ruta, valores}, vidrio: ... } */
function materiales(usdc) {
  const r = new USDCParser().parseData(usdc.buffer.slice(usdc.byteOffset, usdc.byteOffset + usdc.length)).specsByPath, s = {};
  for (const [ruta, { fields }] of Object.entries(r)) {
    const q = ruta.match(/^\/root\/_materials\/((tapa|valvula|tubo|vidrio|cuerpo)\w*)\/Principled_BSDF\.inputs:(diffuseColor|metallic|roughness|ior)$/);
    if (!q) continue;
    s[q[2]] ??= { nombre: q[1], valores: {} };
    if (fields.default !== undefined) s[q[2]].valores[q[3]] = fields.default;
  }
  return s;
}

/** Reduce la textura y vuelve a escalonar los tonos como scripts/41_exportar.py: pesa menos y no se nota. */
async function aligerar(png, lado = LADO) {
  const { data, info } = await sharp(png).resize(lado, lado).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  for (let i = 0; i < data.length; i += 4) {
    const q = data[i + 3] < 64 ? 32 : data[i + 3] < 115 ? 16 : 8; // donde casi no hay opacidad el color no se ve
    for (let k = 0; k < 3; k++) data[i + k] = Math.min(255, Math.round(data[i + k] / q) * q);
    data[i + 3] = Math.min(255, Math.round(data[i + 3] / 6) * 6);
  }
  return sharp(data, { raw: info }).png({ compressionLevel: 9, adaptiveFiltering: true }).toBuffer();
}

/* ---------- mallas ---------- */
const f = (n) => String(+n.toFixed(6));
const v3 = (p) => `(${p.map((q) => f(q / 1000)).join(', ')})`; // mm a m
/** Poligono convexo plano; uv: rectangulo del atlas en px. */
function plano(nombre, puntos, material, uv, caja) {
  const n = puntos.length, st = puntos.map(([x, y]) => uv ? `(${f((uv[0] + (x - caja[0]) / caja[2] * uv[2]) / ATLAS)}, ${f(1 - (uv[1] + (caja[1] - y) / caja[3] * uv[3]) / ATLAS)})` : '(0, 0)');
  return malla(nombre, puntos, Array.from({ length: n - 2 }, (_, i) => [0, i + 1, i + 2]), puntos.map(() => [0, 0, 1]), st, material);
}
function malla(nombre, puntos, caras, normales, st, material) {
  return `def Mesh "${nombre}" (\n prepend apiSchemas = ["MaterialBindingAPI"]\n) {
 uniform bool doubleSided = 1
 int[] faceVertexCounts = [${caras.map(() => 3).join(', ')}]
 int[] faceVertexIndices = [${caras.flat().join(', ')}]
 rel material:binding = </Root/Materials/${material}>
 normal3f[] normals = [${normales.map((n) => `(${n.map(f).join(', ')})`).join(', ')}] (\n  interpolation = "vertex"\n )
 point3f[] points = [${puntos.map(v3).join(', ')}]
 texCoord2f[] primvars:st = [${st.join(', ')}] (\n  interpolation = "vertex"\n )
 uniform token subdivisionScheme = "none"
}\n`;
}
/** Rectangulo redondeado con centro en (cx, cy) y altura z. */
function placa(nombre, cx, cy, z, w, h, r, material, uv) {
  const p = [];
  for (const [sx, sy, a] of [[1, 1, 0], [-1, 1, 90], [-1, -1, 180], [1, -1, 270]]) for (let i = 0; i <= 8; i++) {
    const t = (a + i * 11.25) * Math.PI / 180; p.push([cx + sx * (w / 2 - r) + r * Math.cos(t), cy + sy * (h / 2 - r) + r * Math.sin(t), z]);
  }
  return plano(nombre, p, material, uv, [cx - w / 2, cy + h / 2, w, h]);
}
/** Boton en forma de gota aplanada: se nota que se puede tocar. */
function gota(nombre, r, alto, material, [u, v, lado]) {
  const P = [[0, 0, alto]], N = [[0, 0, 1]], C = [], A = 5, S = 40;
  for (let i = 1; i <= A; i++) for (let j = 0; j < S; j++) {
    const t = i / A * Math.PI / 2, a = j / S * 2 * Math.PI, n = [Math.sin(t) * Math.cos(a) / r, Math.sin(t) * Math.sin(a) / r, Math.cos(t) / alto], l = Math.hypot(...n);
    P.push([r * Math.sin(t) * Math.cos(a), r * Math.sin(t) * Math.sin(a), alto * Math.cos(t)]); N.push(n.map((q) => q / l));
  }
  for (let j = 0; j < S; j++) C.push([0, 1 + j, 1 + (j + 1) % S]);
  for (let i = 0; i < A - 1; i++) for (let j = 0; j < S; j++) { const a = 1 + i * S + j, b = 1 + i * S + (j + 1) % S; C.push([a, a + S, b + S], [a, b + S, b]); }
  return malla(nombre, P, C, N, P.map(([x, y]) => `(${f((u + (x / r + 1) / 2 * lado) / ATLAS)}, ${f(1 - (v + (1 - y / r) / 2 * lado) / ATLAS)})`), material);
}
function aro(nombre, x, y, z, r0, r1, material) {
  const P = [], C = [], S = 48;
  for (let j = 0; j < S; j++) { const a = j / S * 2 * Math.PI; for (const r of [r0, r1]) P.push([x + r * Math.cos(a), y + r * Math.sin(a), z]); }
  for (let j = 0; j < S; j++) { const a = 2 * j, b = 2 * ((j + 1) % S); C.push([a, a + 1, b + 1], [a, b + 1, b]); }
  return malla(nombre, P, C, P.map(() => [0, 0, 1]), P.map(() => '(0, 0)'), material);
}
/** Barra fina entre dos puntos alineados con un eje. */
function barra(nombre, a, b, g = .35) {
  const lo = a.map((q, i) => Math.min(q, b[i]) - g / 2), hi = a.map((q, i) => Math.max(q, b[i]) + g / 2), P = [], N = [], C = [];
  for (let e = 0; e < 3; e++) for (const s of [0, 1]) {
    const [p, q] = [(e + 1) % 3, (e + 2) % 3], k = P.length;
    for (const [i, j] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { const c = []; c[e] = s ? hi[e] : lo[e]; c[p] = i ? hi[p] : lo[p]; c[q] = j ? hi[q] : lo[q]; P.push(c); const n = [0, 0, 0]; n[e] = s ? 1 : -1; N.push(n); }
    C.push(...(s ? [[k, k + 1, k + 2], [k, k + 2, k + 3]] : [[k, k + 2, k + 1], [k, k + 3, k + 2]]));
  }
  return malla(nombre, P, C, N, P.map(() => '(0, 0)'), 'tinta');
}

/* ---------- acciones al tocar ---------- */
const lista = (r) => r.length === 1 ? `<${r[0]}>` : `[${r.map((q) => `<${q}>`).join(', ')}]`;
const S0 = '/Root/Scenes/Scene';
function conducta(id, disparo, cambios) {
  const ruta = `${S0}/Behaviors/${id}`;
  return `def Preliminary_Behavior "${id}" {
 rel triggers = <${ruta}/Disparo>
 rel actions = <${ruta}/Acciones>
 uniform bool exclusive = 0
 def Preliminary_Trigger "Disparo" {
${disparo}
 }
 def Preliminary_Action "Acciones" {
  rel actions = ${lista(cambios.map((_, i) => `${ruta}/Acciones/Cambio${i}`))}
  token info:id = "Group"
  bool loops = 0
  int performCount = 1
  token type = "parallel"
${cambios.map(({ objetos, ver }, i) => `  def Preliminary_Action "Cambio${i}" {
   rel affectedObjects = ${lista(objetos)}
   double duration = 0
   token easeType = "none"
   token info:id = "Visibility"
   token motionType = "none"
   double moveDistance = 0
   token style = "basic"
   token type = "${ver ? 'show' : 'hide'}"
  }`).join('\n')}
 }
}\n`;
}
const alTocar = (r) => `  rel affectedObjects = <${r}>\n  token info:id = "TapGesture"`;
const ALINICIO = '  token info:id = "SceneTransition"\n  token type = "enter"';

/* ---------- rotulos: se dibujan con las letras y colores de la pagina ---------- */
async function rotulos(e, trabajo) {
  const cm = (mm) => `${(mm / 10).toLocaleString('es', { maximumFractionDigits: 1 })} cm`; // igual que datos/formato.ts
  const caja = (x, y, w, h, c, s = '') => `<div style="left:${x}px;top:${y}px;width:${w}px;height:${h}px;${s}">${c}</div>`;
  const fuentes = [[300, 'light'], [400, 'regular'], [500, 'medium']].map(([p, n]) => `@font-face{font-family:C;font-weight:${p};src:url('${pathToFileURL(join(WEB, `public/fuentes/clash-grotesk-${n}.woff2`)).href}')}`).join('');
  const paneles = muchos(e) ? caja(0, 0, 1000, 570, `<b>${e.nombre}${e.capacidad_ml ? `<small> ${e.capacidad_ml} ml</small>` : ''}</b><u>Toca un color</u>`, 'background:#fff')
    + e.colores.map((c, i) => caja(1020, i * 80, 580, 70, `<em style="right:4px;top:11px;font-size:38px">${c.nombre}</em>`, 'background:#fff')).join('')
    : e.colores.map((c, i) => caja((i % 2) * 1020, (i >> 1) * 420, 1000, 420, `<b>${e.nombre}${e.capacidad_ml ? `<small> ${e.capacidad_ml} ml</small>` : ''}</b><em>${c.nombre}</em>${e.colores.length > 1 && !movil(e) ? '<u>Toca un color</u>' : ''}`, 'background:#fff')).join('');
  const inter = ['Medidas', ...(movil(e) ? ['Tapa'] : [])].flatMap((n) => [[n, 1], [n, 0]]).map(([n, si], i) => caja(i * 400, 1280, 400, 90, `<s>${n}</s><i class="${si ? 'si' : ''}"></i>`, 'background:#fff')).join('');
  const medidas = ['alto', 'ancho', 'fondo', ...(movil(e) ? ['alto_sin_tapa'] : [])].map((m, i) => caja(i * 400, 1360, 260, 70, `<q>${m[0].toUpperCase() + m.slice(1).replace('_sin_tapa', '')} <strong>${cm(e.medidas_mm[m])}</strong></q>`, 'background:#fff')).join('');
  const claro = (h) => [1, 3, 5].every((k) => parseInt(h.slice(k, k + 2), 16) > 200), vidrio = (a, b, c) => muchos(e) && claro(b) && claro(c) ? [a, '#b4c5ca', '#8da3aa'] : [a, b, c]; // junto a los pintados, el transparente se perderia sobre el blanco
  const muestras = e.colores.map(({ muestra }, i) => [...vidrio(...muestra), i]).map(([a, b, c, i]) => caja(i * 140, 1460, 120, 120, '', `background:linear-gradient(${a} 34%,${b} 34%,${c})`)).join('');
  const html = join(trabajo, 'rotulos.html'), png = join(trabajo, 'rotulos.png');
  writeFileSync(html, `<!doctype html><meta charset="utf-8"><style>${fuentes}body{margin:0;background:#fff;font:400 38px C;color:#1b1b1f}div{position:absolute;overflow:hidden}
b{position:absolute;left:50px;top:34px;font-weight:300;font-size:66px;letter-spacing:-.02em}small{font-size:42px;font-weight:400;letter-spacing:0;color:#55555c}em{position:absolute;right:50px;top:52px;font-style:normal;font-weight:500;font-size:42px;color:#4429ad}
u{position:absolute;left:52px;bottom:44px;text-decoration:none;color:#55555c}s{position:absolute;left:20px;top:20px;text-decoration:none;font-weight:500;font-size:42px}
i{position:absolute;right:20px;top:12px;width:112px;height:66px;border-radius:33px;background:#a9a9b0}i::after{content:'';position:absolute;left:7px;top:7px;width:52px;height:52px;border-radius:50%;background:#fff}i.si{background:#7959f8}i.si::after{left:53px}
q{quotes:none;display:grid;grid-auto-flow:column;gap:10px;place-content:center;height:100%;font-size:38px;color:#55555c}strong{font-weight:500;color:#1b1b1f}</style>${paneles}${inter}${medidas}${muestras}`);
  execFileSync(chrome, ['--headless=new', '--hide-scrollbars', '--allow-file-access-from-files', '--force-device-scale-factor=1', `--user-data-dir=${join(trabajo, 'perfil')}`, `--window-size=${ATLAS},${ATLAS}`, '--virtual-time-budget=2000', `--screenshot=${png}`, pathToFileURL(html).href], { stdio: 'ignore', timeout: 40000 });
  return sharp(png).removeAlpha().png({ compressionLevel: 9 }).toBuffer();
}

function escena(e, porColor, inicial, conTapa = true) {
  const ids = e.colores.map((c) => c.id), clave = (c) => 'color_' + c.replace(/\W/g, '_'), grupo = (c) => `${S0}/${clave(c)}`;
  const varios = ids.length > 1;           // con un solo color no hay botones que tocar
  const { alto, ancho, fondo } = e.medidas_mm, doble = muchos(e), quita = movil(e), PANEL_ = doble ? GRANDE : PANEL, fila = doble ? Math.ceil(ids.length / 2) : ids.length;
  const bx = (i) => (i % fila - ((doble && i >= fila ? ids.length - fila : fila) - 1) / 2) * (doble ? 13.5 : 15), by = (i) => doble ? (i < fila ? 7.5 : -7.5) : 0, x = ancho / 2, z = fondo / 2;
  const enPanel = (c) => ` def Xform "Lamina" {\n  double3 xformOp:translate = ${v3([0, PANEL_.y, PANEL_.z])}\n  float xformOp:rotateX = ${PANEL_.giro}\n  uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateX"]\n${c} }\n`;
  // Los colores con vidrio comparten la malla del primero y solo cambian sus materiales. Los que traen varias texturas van completos.
  const comun = ids.find((c) => porColor[c].textura), M = porColor[comun]?.mat;
  const cambiar = (c) => c === comun || !porColor[c].textura ? '' : `  over "_materials" {\n${['tapa', 'valvula', 'tubo', 'vidrio', 'cuerpo'].filter((q) => M[q]).map((q) => {
    const v = Object.entries(porColor[c].mat[q].valores).map(([k, n]) => `     ${k === 'diffuseColor' ? 'color3f' : 'float'} inputs:${k} = ${Array.isArray(n) || ArrayBuffer.isView(n) ? `(${[...n].map(f).join(', ')})` : f(n)}`).join('\n');
    return `   over "${M[q].nombre}" {\n    over "Principled_BSDF" {\n${v}\n    }\n${/vidrio|cuerpo/.test(q) ? `    over "Image_Texture" {\n     asset inputs:file = @./textures/${porColor[c].textura}@\n    }\n` : ''}   }\n`;
  }).join('')}  }\n`;
  const fuera = (n) => `  over "${n}" (\n   active = false\n  ) {\n  }\n`;
  const colores = ids.map((c, i) => `def Xform "${clave(c)}" {
 def Xform "Envase" (\n  prepend references = @./${porColor[c].textura ? comun : c}.usdc@</root>\n ) {
${cambiar(c)}${quita ? fuera('tapa') : ''} }
${enPanel((doble ? placa('nombre', 16.6, 20.8, .3, 58, 7, 1, 'rotulos', [1020, i * 80, 580, 70]) : placa('fondo', 0, 0, 0, PANEL.w, PANEL.h, 6, 'rotulos', [(i % 2) * 1020, (i >> 1) * 420, 1000, 420])) + (varios ? aro('aro', bx(i), by(i), .5, 6.7, 7.5, 'acento') : ''))}}\n`).join('');
  // La tapa que se quita es una sola para todos los colores: el mismo modelo, sin sus demas piezas.
  const suelta = quita ? `def Xform "Tapa" (\n prepend references = @./${comun}.usdc@</root>\n) {\n${['cuerpo', 'tubo', 'valvula'].map(fuera).join('')}}\n` : '';
  const botones = (doble ? placa('fondo', 0, 0, 0, GRANDE.w, GRANDE.h, 6, 'rotulos', [0, 0, 1000, 570]) : '') + (varios ? ids : []).map((c, i) => `def Xform "boton_${clave(c)}" {\n  double3 xformOp:translate = ${v3([bx(i), by(i), .3])}\n  uniform token[] xformOpOrder = ["xformOp:translate"]\n${gota('gota', 5.6, 2.2, 'muestras', [i * 140, 1460, 120])}}\n`).join('')
    + [['si', 0], ['no', 400]].map(([n, u]) => `def Xform "medidas_${n}" {\n${placa('interruptor', 28, doble ? -21.5 : -14, .8, 40, 9, 4, 'rotulos', [u, 1280, 400, 90])}}\n`).join('')
    + (quita ? [['si', 800], ['no', 1200]] : []).map(([n, u]) => `def Xform "tapa_${n}" {\n${placa('interruptor', -28, -14, .8, 40, 9, 4, 'rotulos', [u, 1280, 400, 90])}}\n`).join('');
  const aire = 8, t = 2.5, lx = -x - aire, az = z + aire, fx = x + aire;
  const trazar = (l) => l.map(([n, a, b, eje]) => { const s = [0, 0, 0]; s[eje] = t; const mas = (p, k) => p.map((q, i) => q + k * s[i]); return barra(n, a, b) + barra(`${n}_a`, mas(a, -1), mas(a, 1)) + barra(`${n}_b`, mas(b, -1), mas(b, 1)); }).join('');
  const lineas = trazar([['alto', [lx, 0, z], [lx, alto, z], 0], ['ancho', [-x, .4, az], [x, .4, az], 2], ['fondo', [fx, .4, -z], [fx, .4, z], 0]]);
  const etiqueta = (n, i, cx, cy, cz) => `def Xform "etiqueta_${n}" {\n  double3 xformOp:translate = ${v3([cx, cy, cz])}\n  uniform token[] xformOpOrder = ["xformOp:translate"]\n${placa('placa', 0, 0, 0, 27, 7.27, 3.5, 'rotulos', [i * 400, 1360, 260, 70])}}\n`;
  const todas = `${lineas}${etiqueta('alto', 0, lx, alto / 2, z + .6)}${etiqueta('ancho', 1, 0, 4.4, az + .6)}${etiqueta('fondo', 2, fx + 9, 4.4, 0)}`, bajo = e.medidas_mm.alto_sin_tapa;
  const medidas = `def Xform "medidas" {\n${quita ? `def Xform "con_tapa" {\n${todas}}\ndef Xform "sin_tapa" {\n${trazar([['alto', [lx, 0, z], [lx, bajo, z], 0]])}${etiqueta('alto', 3, lx, bajo / 2, z + .6)}}\n` : todas}}\n`;
  const L = `${S0}/Botones/Lamina`, si = `${L}/medidas_si`, no = `${L}/medidas_no`, med = `${S0}/medidas`;
  const puesta = [`${S0}/Tapa`, `${L}/tapa_si`, `${med}/con_tapa`], quitada = [`${L}/tapa_no`, `${med}/sin_tapa`]; // lo que se ve con la tapa y sin ella
  const conductas = conducta('Inicio', ALINICIO, [{ objetos: [...ids.filter((c) => c !== inicial).map(grupo), no, ...(quita ? conTapa ? quitada : puesta : [])], ver: false }])
    + (varios ? ids : []).map((c) => conducta(`Elegir_${clave(c)}`, alTocar(`${L}/boton_${clave(c)}`), [{ objetos: [grupo(c)], ver: true }, { objetos: ids.filter((q) => q !== c).map(grupo), ver: false }])).join('')
    + conducta('OcultarMedidas', alTocar(si), [{ objetos: [no], ver: true }, { objetos: [med, si], ver: false }])
    + conducta('MostrarMedidas', alTocar(no), [{ objetos: [med, si], ver: true }, { objetos: [no], ver: false }])
    + (quita ? conducta('QuitarTapa', alTocar(`${L}/tapa_si`), [{ objetos: quitada, ver: true }, { objetos: puesta, ver: false }])
      + conducta('PonerTapa', alTocar(`${L}/tapa_no`), [{ objetos: puesta, ver: true }, { objetos: quitada, ver: false }]) : '');
  const conTextura = (n, entrada, extra) => `def Material "${n}" {
 token outputs:surface.connect = </Root/Materials/${n}/Superficie.outputs:surface>
 def Shader "Superficie" {
  uniform token info:id = "UsdPreviewSurface"
  color3f inputs:${entrada}.connect = </Root/Materials/${n}/Imagen.outputs:rgb>
${extra}
  token outputs:surface
 }
 def Shader "Imagen" {
  uniform token info:id = "UsdUVTexture"
  asset inputs:file = @./textures/rotulos.png@
  token inputs:sourceColorSpace = "sRGB"
  float2 inputs:st.connect = </Root/Materials/${n}/Coordenadas.outputs:result>
  token inputs:wrapS = "clamp"
  token inputs:wrapT = "clamp"
  float3 outputs:rgb
 }
 def Shader "Coordenadas" {
  uniform token info:id = "UsdPrimvarReader_float2"
  string inputs:varname = "st"
  float2 outputs:result
 }
}\n`;
  const liso = (n, color, met, rug) => `def Material "${n}" {
 token outputs:surface.connect = </Root/Materials/${n}/Superficie.outputs:surface>
 def Shader "Superficie" {
  uniform token info:id = "UsdPreviewSurface"
  color3f inputs:diffuseColor = (${color.join(', ')})
  float inputs:metallic = ${met}
  float inputs:roughness = ${rug}
  token outputs:surface
 }
}\n`;
  return `#usda 1.0
(
 defaultPrim = "Root"
 metersPerUnit = 1
 upAxis = "Y"
)
def Xform "Root" (
 kind = "component"
) {
def Scope "Scenes" (
 kind = "sceneLibrary"
) {
def Xform "Scene" (
 prepend apiSchemas = ["Preliminary_AnchoringAPI"]
 customData = {
  bool preliminary_collidesWithEnvironment = 0
  string sceneName = "Scene"
 }
 sceneName = "Scene"
) {
 token preliminary:anchoring:type = "plane"
 token preliminary:planeAnchoring:alignment = "horizontal"
${colores}${suelta}def Xform "Botones" {
${enPanel(botones)}}
${medidas}def Scope "Behaviors" {
${conductas}}
}
}
def Scope "Materials" {
${conTextura('rotulos', 'emissiveColor', '  color3f inputs:diffuseColor = (0, 0, 0)\n  float inputs:roughness = 1')}${conTextura('muestras', 'diffuseColor', '  float inputs:roughness = 0.25')}${liso('acento', [.19, .1, .94], 0, .5)}${liso('tinta', [.01, .01, .012], 0, .8)}}
}
`;
}

const formato = (t) => t.replace(/^( *)(\)|(?:def|over) .*) \{$/gm, '$1$2\n$1{'); // cada llave en su linea
const trabajo = mkdtempSync(join(tmpdir(), 'panel-ar-'));
try {
  for (const archivo of readdirSync(DATOS).filter((n) => n.endsWith('.json') && (!SOLO.length || SOLO.includes(n.slice(0, -5))))) {
    const id = archivo.slice(0, -5), e = JSON.parse(readFileSync(join(DATOS, archivo), 'utf8')), carpeta = join(WEB, 'public/modelos', id), salida = join(carpeta, 'panel');
    const porColor = {}, texturas = [], modelos = [];
    for (const { id: c } of e.colores) {
      const z = abrir(join(carpeta, `${c}.usdz`)), usdc = Object.entries(z).find(([n]) => n.endsWith('.usdc'))[1], tex = Object.entries(z).find(([n]) => n.endsWith('.png'));
      const varias = Object.entries(z).filter(([n]) => n.endsWith('.png'));
      if (varias.length > 1) { // tapa con trenzado, por ejemplo: cada color lleva su modelo y sus texturas
        porColor[c] = {}; modelos.push([`${c}.usdc`, usdc, false]);
        for (const [n, png] of varias) {
          const previa = texturas.find(([q]) => q === n);
          if (!previa) texturas.push([n, !e.textura_intacta && (await sharp(png).metadata()).width > LADO ? await aligerar(png) : png, crc(png)]);
          else if (previa[2] !== crc(png)) throw new Error(`Dos colores de ${id} usan texturas distintas con el mismo nombre: ${n}`);
        }
        continue;
      }
      const igual = tex && texturas.find(([, , huella]) => huella === crc(tex[1])); // dos cristales con distinta tapa comparten vidrio
      porColor[c] = { mat: materiales(usdc), textura: tex && (igual ? igual[0].split('/').at(-1) : modelos.some(([, , v]) => v) ? `vidrio_${c}.png` : tex[0].split('/').at(-1)) }; // el primero conserva el nombre que su modelo espera
      if (tex && !igual) texturas.push([`textures/${porColor[c].textura}`, e.textura_intacta ? tex[1] : await aligerar(tex[1], e.colores.length > 1 ? LADO : 2048), crc(tex[1])]);
      if (!tex || !modelos.some(([, , vidrio]) => vidrio)) modelos.push([`${c}.usdc`, usdc, !!tex]);
    }
    const imagen = await rotulos(e, trabajo);
    mkdirSync(salida, { recursive: true });
    for (const { id: c } of e.colores) for (const con of movil(e) ? [true, false] : [true]) {
      const n = con ? c : `${c}_sin-tapa`, b = cerrar([['escena.usda', Buffer.from(formato(escena(e, porColor, c, con)))], ...modelos.map(([n, d]) => [n, d]), ['textures/rotulos.png', imagen], ...texturas.map(([n, d]) => [n, d])]);
      writeFileSync(join(salida, `${n}.usdz`), b); console.log('OK', `${id}/panel/${n}.usdz`, (b.length / 1e6).toFixed(1), 'MB');
    }
  }
} finally { try { rmSync(trabajo, { recursive: true, force: true }); } catch { /* lo limpia el sistema */ } }
