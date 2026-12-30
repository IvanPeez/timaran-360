/** Optimiza los GLB finales de un envase sin comprimir la malla, comprueba las metas de AR y los deja en su pagina de prueba.
 *  Uso, desde la raiz: node envases/comun/optimizar.mjs envase-02 rassas
 *  Con un tercer dato hace solo esos colores: optimizar.mjs envase-05 bala celeste,naranja */
import { copyFileSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { fileURLToPath } from 'node:url';

const [id, prefijo, colores] = process.argv.slice(2), correr = promisify(execFile);
if (!/^[\w-]+$/.test(id ?? '') || !/^[\w-]+$/.test(prefijo ?? '')) throw new Error('Uso: optimizar.mjs envase-02 rassas');
const base = fileURLToPath(new URL(`../${id}/export/`, import.meta.url)), MB = (f) => statSync(f).size / 1e6;
const no = ['compress', 'texture-compress', 'simplify', 'join', 'flatten', 'instance', 'palette', 'weld'].flatMap((x) => [`--${x}`, 'false']);
const cli = (...a) => correr('npx', ['--yes', '@gltf-transform/cli@4', ...a.map((x) => `"${x}"`)], { shell: true });
let mal = 0;
await Promise.all(readdirSync(base + 'final').filter((f) => f.endsWith('_android.glb') && (!colores || colores.split(',').includes(f.slice(7, -12)))).map(async (f) => {
  const color = f.slice(7, -12), glb = `${base}muestra/${prefijo}_${color}.glb`, usdz = `${base}muestra/${prefijo}_${color}.usdz`;
  // las tangentes van en el archivo para que el relieve se vea igual en todos los visores
  await cli('tangents', `${base}final/${f}`, glb); await cli('weld', glb, glb); await cli('optimize', glb, glb, ...no); copyFileSync(`${base}final/envase_${color}_ios.usdz`, usdz);
  const v = (await cli('validate', glb)).stdout, b = readFileSync(glb), j = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)));
  const tris = j.meshes.flatMap((m) => m.primitives).reduce((s, p) => s + j.accessors[p.indices].count / 3, 0);
  const px = Math.max(0, ...(j.images ?? []).map((i) => { const o = 28 + b.readUInt32LE(12) + (j.bufferViews[i.bufferView].byteOffset ?? 0); return Math.max(b.readUInt32BE(o + 16), b.readUInt32BE(o + 20)); }));
  const ok = /No errors found/.test(v) && /No warnings found/.test(v) && MB(glb) < 5 && MB(usdz) < 5 && tris < 60000 && px <= 2048; mal += !ok;
  console.log(ok ? 'OK' : 'FALLO', color, 'GLB MB', MB(glb).toFixed(2), 'USDZ MB', MB(usdz).toFixed(2), 'triangulos', tris, 'textura px', px, 'mallas', j.nodes.map((n) => n.name).join(' '));
  if (!ok) console.log(v.replace(/\x1b\[\d+m/g, ''));
}));
process.exitCode = mal ? 1 : 0;
