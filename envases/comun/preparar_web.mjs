/** Lleva a web/ los modelos aprobados de un envase y escribe su ficha con medidas.json y materiales.json.
 *  No toca ningun otro envase. Uso, desde la raiz: node envases/comun/preparar_web.mjs envase-02 aprobado_v05 rassas
 *  Conserva lo que se edita a mano en la ficha: nombre, enlace, orden y muestras de color. Un envase redondo usa su diametro como ancho y fondo.
 *  Despues, desde web/: npm run miniaturas, npm run derivados y npm run build. */
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const [id, version, prefijo] = process.argv.slice(2);
if (![id, version, prefijo].every((x) => /^[\w-]+$/.test(x ?? ''))) throw new Error('Uso: preparar_web.mjs envase-02 aprobado_v05 rassas');
const ruta = (r) => fileURLToPath(new URL(`../../${r}`, import.meta.url)), json = (r) => JSON.parse(readFileSync(ruta(r), 'utf8'));
const M = json(`envases/${id}/medidas.json`), V = json(`envases/${id}/materiales.json`).variantes, m = (...ks) => { const k = ks.find((x) => M[x]?.confirmado) ?? ks.find((x) => M[x]) ?? ks[0]; if (!M[k]?.confirmado) throw new Error(`Medida sin confirmar: ${k}`); return M[k].valor; };
const modelos = `web/public/modelos/${id}`, ficha = `web/src/content/envases/${id}.json`; mkdirSync(ruta(modelos), { recursive: true });
for (const c of Object.keys(V)) for (const e of ['glb', 'usdz']) copyFileSync(ruta(`envases/${id}/export/${version}/${prefijo}_${c}.${e}`), ruta(`${modelos}/${c}.${e}`));
// Tapa que se quita: el modelo sin ella solo lo usa la app de Google; la pagina y el iPhone esconden la pieza.
const movil = existsSync(ruta(`envases/${id}/export/${version}/${prefijo}_${Object.keys(V)[0]}_sin-tapa.glb`));
if (movil) for (const c of Object.keys(V)) copyFileSync(ruta(`envases/${id}/export/${version}/${prefijo}_${c}_sin-tapa.glb`), ruta(`${modelos}/${c}_sin-tapa.glb`));
const d = existsSync(ruta(ficha)) ? json(ficha) : { nombre: prefijo[0].toUpperCase() + prefijo.slice(1), enlace: `${prefijo}-${m('capacidad_ml')}`, orden: readdirSync(ruta('web/src/content/envases')).length + 1 };
const CRISTAL = ['#eef3f4', '#d5e0e2']; // vidrio transparente, cuando la ficha del modelo solo trae el color de la tapa
const previos = Object.fromEntries((d.colores ?? []).map((c) => [c.id, c]));
Object.assign(d, { capacidad_ml: m('capacidad_ml'), medidas_mm: { alto: m('alto_total_con_tapa', 'alto_total'), ancho: m('ancho_maximo', 'ancho', 'vidrio_diametro', 'tapa_ancho_inferior'), fondo: m('fondo_maximo', 'fondo', 'fondo_en_ventana', 'vidrio_diametro', 'tapa_ancho_inferior'), ...(movil && { alto_sin_tapa: m('alto_hombro') + m('valvula_alto') }), ...(M.tapa_diametro || M.tapa_ancho_inferior ? { tapa: m('tapa_diametro', 'tapa_ancho_inferior') } : { boquilla: m('boquilla_diametro') }), ...(M.panel_frontal_ancho?.confirmado && { panel_ancho: m('panel_frontal_ancho'), panel_alto: m('panel_frontal_alto') }) },
  colores: Object.entries(V).map(([k, v]) => ({ ...previos[k], id: k, nombre: v.nombre, muestra: previos[k]?.muestra ?? (typeof v.muestra === 'string' ? [v.muestra, ...CRISTAL] : v.muestra), ...(v.exposicion && { exposicion: v.exposicion }) })) });
writeFileSync(ruta(ficha), JSON.stringify(d, null, 1) + '\n'); console.log('OK', ficha, d.nombre, d.colores.map((c) => c.id).join(' '));
