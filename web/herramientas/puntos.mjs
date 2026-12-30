/** npm run puntos: la silueta de cada envase en pocos puntos (src/datos/puntos.json), para el cargador (scripts/nube.ts).
 *  Se reparten parejo sobre las caras de vidrio y tapa del .glb. 3 bytes por punto, ordenados de la base a la tapa. */
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const WEB = fileURLToPath(new URL('..', import.meta.url)), DATOS = join(WEB, 'src/content/envases');
const CUANTOS = 1300, MUESTRAS = 9000;
const salida = {};
for (const f of readdirSync(DATOS).filter((n) => n.endsWith('.json')).sort()) {
  const id = f.slice(0, -5), e = JSON.parse(readFileSync(join(DATOS, f), 'utf8'));
  const g = readFileSync(join(WEB, 'public/modelos', id, `${e.colores[0].id}.glb`)), largo = g.readUInt32LE(12), j = JSON.parse(g.subarray(20, 20 + largo)), bin = g.subarray(28 + largo);
  let semilla = 7; const azar = () => { semilla = (semilla * 16807) % 2147483647; return semilla / 2147483647; }; // siempre el mismo resultado
  const caras = []; let total = 0;
  for (const nodo of j.nodes) {
    if (nodo.mesh === undefined || /tubo|valvula|liquido/i.test(nodo.name)) continue;
    if (nodo.matrix || nodo.translation || nodo.rotation || nodo.scale) throw new Error(`${id}: ${nodo.name} tiene transformaciones sin aplicar`);
    for (const p of j.meshes[nodo.mesh].primitives) {
      const a = j.accessors[p.attributes.POSITION], v = j.bufferViews[a.bufferView], paso = v.byteStride ?? 12, o = (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
      const x = j.accessors[p.indices], w = j.bufferViews[x.bufferView], q = (w.byteOffset ?? 0) + (x.byteOffset ?? 0);
      const ind = (i) => x.componentType === 5125 ? bin.readUInt32LE(q + i * 4) : bin.readUInt16LE(q + i * 2), pt = (i) => [0, 4, 8].map((k) => bin.readFloatLE(o + i * paso + k));
      for (let i = 0; i < x.count; i += 3) {
        const [A, B, C] = [pt(ind(i)), pt(ind(i + 1)), pt(ind(i + 2))], u = B.map((n, k) => n - A[k]), z = C.map((n, k) => n - A[k]);
        total += Math.hypot(u[1] * z[2] - u[2] * z[1], u[2] * z[0] - u[0] * z[2], u[0] * z[1] - u[1] * z[0]); caras.push([total, A, u, z]);
      }
    }
  }
  const nube = Array.from({ length: MUESTRAS }, () => {
    const m = azar() * total; let a = 0, b = caras.length - 1; while (a < b) { const c = (a + b) >> 1; if (caras[c][0] < m) a = c + 1; else b = c; }
    let r = azar(), s = azar(); if (r + s > 1) { r = 1 - r; s = 1 - s; }
    const [, A, u, z] = caras[a]; return A.map((n, k) => n + u[k] * r + z[k] * s);
  });
  // Reparto parejo: cada vez se toma la muestra mas alejada de las ya elegidas.
  const lejos = new Float64Array(MUESTRAS).fill(Infinity), elegidos = []; let actual = 0;
  while (elegidos.length < CUANTOS) {
    const p = nube[actual]; elegidos.push(p); let mejor = 0;
    for (let i = 0; i < MUESTRAS; i++) { const n = nube[i], d = (n[0] - p[0]) ** 2 + (n[1] - p[1]) ** 2 + (n[2] - p[2]) ** 2; if (d < lejos[i]) lejos[i] = d; if (lejos[i] > lejos[mejor]) mejor = i; }
    actual = mejor;
  }
  const alto = e.medidas_mm.alto / 1000; elegidos.sort((a, b) => a[1] - b[1]);
  salida[id] = Buffer.from(elegidos.flatMap(([x, y, z]) => [x / alto + .5, y / alto, z / alto + .5].map((n) => Math.max(0, Math.min(255, Math.round(n * 255)))))).toString('base64');
  console.log('OK', id, j.nodes.map((n) => n.name).join(','), (salida[id].length / 1024).toFixed(1), 'KB');
}
writeFileSync(join(WEB, 'src/datos/puntos.json'), JSON.stringify(salida, null, 1) + '\n');
