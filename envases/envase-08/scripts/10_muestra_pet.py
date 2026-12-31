"""Fase 2 del Ibiza: muestra del PET para probar en AR, con y sin tapa. Formas lisas; el detalle va en la fase 3.
Uso: blender -b --factory-startup --python envases/envase-08/scripts/10_muestra_pet.py -- --envase envase-08"""
import sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
import piezas as P
from piezas import R, MAT, D

bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
h = R.objeto("hueco", P.adentro(D["cuerpo_pared"]), .5); R.informe(h); bpy.data.objects.remove(h)      # volumen de adentro: capacidad hasta el hombro
c = P.cuerpo(); pl = P.material("valvula", *MAT["valvula"]); tb = P.material("tubo", *MAT["tubo"])
v = P.vestir(R.objeto("valvula", R.si.valvula(D), .7, 64), pl); t = [P.vestir(o, tb) for o in P.tubo()]; k = P.vestir(R.objeto("tapa", R.si.tapa(D), .8, 96), P.material("tapa", *MAT["tapa"]))
print("TRIS", {o.name: sum(len(f.vertices) - 2 for f in o.data.polygons) for o in (c, v, *t, k)})
for ext in ("glb", "usdz"):
    P.vestir(c, P.material("cuerpo_" + ext, None, MAT["cuerpo_rugosidad"], P.textura(ext == "usdz"), MAT["cuerpo_ior"]))
    for nombre, extra in (("muestra", [k]), ("muestra_sin-tapa", [])): P.exportar([c, v, *t, *extra], P.SAL / f"ibiza_{nombre}.{ext}")
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(P.ENV / "blender" / "muestra_vidrio.blend"))
