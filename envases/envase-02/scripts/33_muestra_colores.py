"""Los cuatro colores en version de prueba para ver en el celular, antes de la optimizacion de la fase 5.
Uso: blender -b envases/envase-02/blender/envase_trabajo.blend --python envases/envase-02/scripts/33_muestra_colores.py -- --envase envase-02 --color rojo   (despues de 30_materiales.py)"""
import importlib.util, sys
from pathlib import Path
import bpy
import numpy as np
AQUI = Path(__file__).resolve().parent; sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]


def cargar(n): e = importlib.util.spec_from_file_location("m" + n[:2], AQUI / n); m = importlib.util.module_from_spec(e); e.loader.exec_module(m); return m


V, T, M = cargar("10_muestra_vidrio.py"), cargar("20_detalle.py"), cargar("30_materiales.py"); C = sys.argv[sys.argv.index("--color") + 1]; d = M.FICHA["variantes"][C]
T.MUESTRAS, T.LADOS, T.ARCO = 6, 19, 230                     # cordon ligero: solo la parte que se ve
M.aplicar(C); O = bpy.data.objects; real, val, tub, alta = (O[n] for n in ("vidrio", "valvula", "tubo", "tapa")); alta.hide_render = True; alta.name = "tapa_alta"; real.name = "vidrio_real"
tapa = T.tapa(); tapa.name = "tapa"; me = tapa.data; me.materials.clear()
for n in ("tapa", "cordon"): c, metal, rug = d.get(n + "_visor", d[n]); me.materials.append(V.material(f"{n}_{C}", Base_Color=(*c, 1), Metallic=float(metal), Roughness=max(rug, .06)))
lim = 11*len(V.F.circulo(1, 0)); me.polygons.foreach_set("material_index", np.array([int(p.vertices[0] >= lim) for p in me.polygons], np.int32)); me.update()
piel = V.piel(); objs = [piel, tapa]; piel.hide_render = tapa.hide_render = True   # que no tapen el vidrio real al hornear
if "opaco" in d:
    c, metal, rug = d.get("opaco_visor", d["opaco"]); mats = [V.material(f"vidrio_{C}", Base_Color=(*c, 1), Metallic=float(metal), Roughness=rug)]*2
else:
    dentro = "tinte" in d                                    # vidrio de color: valvula y tubo van pintados en la textura, porque la mezcla del visor los taparia
    val.hide_render = tub.hide_render = not dentro; fotos = V.hornear(real, real.data.materials[0])
    mats = [V.material(f"vidrio_{C}_{v}", V.pintar(f"{C}_{v}", fotos, mez, fz, (.30, .02, .02) if dentro else (.84, .89, .90)), Roughness=.04, IOR=1.5) for v, mez, fz in (("android", 0, 1.), ("ios", 1, 1.15))]
    if not dentro:
        for o in (val, tub): o.data.materials.clear(); o.data.materials.append(V.material("plastico", Base_Color=(.62, .64, .65, 1), Roughness=.3)); objs.append(o)
piel.name = "vidrio"; piel.hide_render = tapa.hide_render = False
for mt, ext in zip(mats, (".glb", ".usdz")): piel.data.materials.clear(); piel.data.materials.append(mt); V.exportar(objs, V.SAL / f"rassas_{C}{ext}")
print("TRIS", C, sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons))
