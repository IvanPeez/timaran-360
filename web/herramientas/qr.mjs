/** npm run qr: un QR por referencia hacia /ar/<enlace>/ (el color se elige dentro), y una hoja PDF para probarlos (se escanean o se tocan).
 *  npm run qr -- https://direccion-definitiva/: los de imprenta. Sin direccion usa la pagina de prueba de GitHub.
 *  Salida en export/qr/<sitio>/: SVG para imprenta y PNG. El codificador es el que ya trae npm. */
import { execFileSync, execSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import sharp from 'sharp';

const web = fileURLToPath(new URL('..', import.meta.url));
const pedir = createRequire(join(dirname(process.execPath), 'node_modules/npm/package.json'));
const Codigo = pedir('qrcode-terminal/vendor/QRCode'), nivel = pedir('qrcode-terminal/vendor/QRCode/QRErrorCorrectLevel');

let base = process.argv[2];
if (!base) {
  const [dueno, repositorio] = execSync('git remote get-url origin', { cwd: web, encoding: 'utf8' }).trim().replace(/\.git$/, '').split('/').slice(-2);
  base = `https://${dueno.toLowerCase()}.github.io/${repositorio}/`;
}
base = new URL(base.replace(/\/?$/, '/'));
if (base.protocol !== 'https:') throw new Error('La direccion debe empezar por https:// (el AR lo exige)');
const salida = join(web, '../export/qr', (base.host + base.pathname).replace(/\/$/, '').replaceAll('/', '_'));
mkdirSync(salida, { recursive: true });

/** SVG con el margen blanco de 4 modulos que piden los lectores. */
function dibujar(texto) {
  const q = new Codigo(-1, nivel.M); q.addData(texto); q.make();
  const n = q.getModuleCount(), lado = n + 8;
  let d = '';
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (q.isDark(y, x)) d += `M${x + 4} ${y + 4}h1v1h-1z`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${lado} ${lado}" shape-rendering="crispEdges"><path fill="#fff" d="M0 0h${lado}v${lado}H0z"/><path d="${d}"/></svg>`;
}

const fichas = [], carpeta = join(web, 'src/content/envases');
for (const f of readdirSync(carpeta).filter((x) => x.endsWith('.json'))) {
  const id = f.slice(0, -5), e = JSON.parse(readFileSync(join(carpeta, f), 'utf8'));
  const url = new URL(`ar/${e.enlace}/`, base).href, svg = dibujar(url);
  writeFileSync(join(salida, `${e.enlace}.svg`), svg);
  await sharp(Buffer.from(svg), { density: 1200 }).resize(1200, 1200, { kernel: 'nearest' }).png().toFile(join(salida, `${e.enlace}.png`));
  const foto = pathToFileURL(join(web, 'public/modelos', id, `${e.colores[0].id}.webp`)).href;
  fichas.push(`<a href="${url}"><img src="${foto}" alt=""><div><b>${e.nombre}</b><span>${e.capacidad_ml ? `${e.capacidad_ml} ml` : ''}</span>${svg}</div></a>`);
  console.log('OK', url);
}

const chrome = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync);
if (chrome) {
  const t = mkdtempSync(join(tmpdir(), 'qr-')), hoja = join(t, 'hoja.html');
  const fuente = pathToFileURL(join(web, 'public/fuentes/clash-grotesk-regular.woff2')).href;
  writeFileSync(hoja, `<!doctype html><meta charset="utf-8"><title>Prueba de QR</title><style>
@font-face{font-family:C;src:url('${fuente}')} @page{size:A4;margin:12mm} body{margin:0;font:12pt C,sans-serif;color:#1b1b1f} h1{font-weight:400;font-size:20pt;margin:0} p{margin:2mm 0 6mm}
main{display:grid;grid-template-columns:1fr 1fr;gap:5mm} a{display:flex;align-items:center;gap:2mm;padding:3mm;border-radius:5mm;background:#ececf0;color:inherit;text-decoration:none;break-inside:avoid} img{width:44mm;height:62mm;object-fit:cover} b,span{display:block;font-weight:400} b{font-size:15pt} svg{display:block;width:32mm;margin-top:3mm}</style>
<h1>Prueba de QR</h1><p>En papel o en otra pantalla, escanea el código. En el celular, toca el envase.</p><main>${fichas.join('')}</main>`);
  execFileSync(chrome, ['--headless=new', `--user-data-dir=${join(t, 'perfil')}`, '--allow-file-access-from-files', '--no-pdf-header-footer', `--print-to-pdf=${join(salida, 'hoja-de-prueba.pdf')}`, pathToFileURL(hoja).href], { stdio: 'ignore' });
  try { rmSync(t, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* Chrome aun suelta sus archivos */ }
  console.log('OK hoja-de-prueba.pdf');
}
console.log(salida);
