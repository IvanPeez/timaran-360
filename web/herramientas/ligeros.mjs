/** npm run ligeros: version de cada .glb para ver en la pagina (public/modelos/<id>/ligero/<color>.glb).
 *  Misma forma y mismas caras. Cambia como se guardan: la textura pasa de PNG a WebP, y las normales y coordenadas de textura
 *  de 32 a 16 bits (KHR_mesh_quantization). Los .glb aprobados no se tocan: los sigue usando la app de Google (Scene Viewer). */
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const WEB = fileURLToPath(new URL('..', import.meta.url)), DATOS = join(WEB, 'src/content/envases');
const N = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }, B = { 5121: 1, 5123: 2, 5125: 4, 5126: 4 };

async function aligerar(glb) {
  const largo = glb.readUInt32LE(12), j = JSON.parse(glb.subarray(20, 20 + largo)), bin = glb.subarray(28 + largo);
  const normales = new Set(), uvs = new Set();
  for (const m of j.meshes) for (const { attributes: a } of m.primitives) { normales.add(a.NORMAL); if (a.TEXCOORD_0 !== undefined) uvs.add(a.TEXCOORD_0); }
  // Una textura que se repite usa coordenadas mayores que 1: esas se quedan en 32 bits.
  for (const i of uvs) {
    const a = j.accessors[i], v = j.bufferViews[a.bufferView], ini = (v.byteOffset ?? 0) + (a.byteOffset ?? 0), salto = v.byteStride ?? 8;
    for (let k = 0; k < a.count * 2; k++) { const q = bin.readFloatLE(ini + (k >> 1) * salto + (k & 1) * 4); if (q < -1e-4 || q > 1.0001) { uvs.delete(i); break; } }
  }
  const relieves = new Set((j.materials ?? []).filter((m) => m.normalTexture).map((m) => j.textures[m.normalTexture.index].source));
  const vistas = [], partes = []; let pos = 0;
  const sumar = (b, extra = {}) => { const r = (4 - b.length % 4) % 4; vistas.push({ buffer: 0, byteOffset: pos, byteLength: b.length, ...extra }); partes.push(b, Buffer.alloc(r)); pos += b.length + r; return vistas.length - 1; };
  j.accessors.forEach((a, i) => {
    const v = j.bufferViews[a.bufferView], n = N[a.type], t = n * B[a.componentType], salto = v.byteStride ?? t, ini = (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
    const leer = (k, c) => bin.readFloatLE(ini + k * salto + c * 4);
    delete a.byteOffset;
    if (normales.has(i)) {
      const b = Buffer.alloc(a.count * 8);
      for (let k = 0; k < a.count; k++) for (let c = 0; c < 3; c++) b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, leer(k, c))) * 32767), k * 8 + c * 2);
      Object.assign(a, { bufferView: sumar(b, { byteStride: 8, target: 34962 }), componentType: 5122, normalized: true }); delete a.min; delete a.max;
    } else if (uvs.has(i)) {
      const b = Buffer.alloc(a.count * 4);
      for (let k = 0; k < a.count; k++) for (let c = 0; c < 2; c++) {
        const q = leer(k, c);
        b.writeUInt16LE(Math.round(Math.max(0, Math.min(1, q)) * 65535), k * 4 + c * 2);
      }
      Object.assign(a, { bufferView: sumar(b, { byteStride: 4, target: 34962 }), componentType: 5123, normalized: true }); delete a.min; delete a.max;
    } else {
      const b = Buffer.alloc(a.count * t);
      for (let k = 0; k < a.count; k++) bin.copy(b, k * t, ini + k * salto, ini + k * salto + t);
      a.bufferView = sumar(b, v.target ? { target: v.target } : {});
    }
  });
  const usa = new Set([...(j.extensionsUsed ?? []), 'KHR_mesh_quantization']), exige = new Set([...(j.extensionsRequired ?? []), 'KHR_mesh_quantization']);
  for (const [n, i] of (j.images ?? []).entries()) {
    const v = j.bufferViews[i.bufferView], png = bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength);
    i.bufferView = sumar(await sharp(png).webp(relieves.has(n) ? { lossless: true, effort: 6 } : { quality: 82, alphaQuality: 90, effort: 6, smartSubsample: true, exact: true }).toBuffer()); i.mimeType = 'image/webp';
    usa.add('EXT_texture_webp'); exige.add('EXT_texture_webp');
  }
  for (const t of j.textures ?? []) { t.extensions = { ...t.extensions, EXT_texture_webp: { source: t.source } }; delete t.source; }
  Object.assign(j, { bufferViews: vistas, buffers: [{ byteLength: pos }], extensionsUsed: [...usa], extensionsRequired: [...exige] });
  let texto = Buffer.from(JSON.stringify(j)); texto = Buffer.concat([texto, Buffer.alloc((4 - texto.length % 4) % 4, 32)]);
  const cab = Buffer.alloc(20), cb = Buffer.alloc(8); cab.write('glTF'); cab.writeUInt32LE(2, 4); cab.writeUInt32LE(28 + texto.length + pos, 8); cab.writeUInt32LE(texto.length, 12); cab.write('JSON', 16);
  cb.writeUInt32LE(pos, 0); cb.write('BIN\0', 4);
  return Buffer.concat([cab, texto, cb, ...partes]);
}

for (const f of readdirSync(DATOS).filter((n) => n.endsWith('.json'))) {
  const id = f.slice(0, -5), carpeta = join(WEB, 'public/modelos', id); mkdirSync(join(carpeta, 'ligero'), { recursive: true });
  await Promise.all(JSON.parse(readFileSync(join(DATOS, f), 'utf8')).colores.map(async ({ id: c }) => {
    const a = readFileSync(join(carpeta, `${c}.glb`)), b = await aligerar(a); writeFileSync(join(carpeta, 'ligero', `${c}.glb`), b);
    console.log('OK', `${id}/ligero/${c}.glb`, (a.length / 1e6).toFixed(2), '->', (b.length / 1e6).toFixed(2), 'MB');
  }));
}
