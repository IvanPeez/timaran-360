"""Fase 2 de un envase redondo: muestra de vidrio para probar en AR, con la tapa lisa y sin tubo. De la valvula, solo el anillo a la vista si silueta.py lo define. Deja <prefijo>_muestra.glb y .usdz.
Uso: blender -b --factory-startup --python envases/comun/redondo_10_muestra.py -- --envase envase-05"""
import sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ENV, crudo
import redondo as R, redondo_vidrio as V

TAPA = (.012, .012, .42, 1)                                            # azul provisional: el color real se ajusta en la fase 4
PLASTICO = (.62, .63, .63, 1)                                         # anillo claro de la valvula, provisional
bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
real, c = V.real(); print("CAPACIDAD ml", round(c, 1), "dato", crudo("capacidad_ml"), "VIDRIO ml y aristas abiertas", *np.round(V.volumen(real), 1))
fotos = V.hornear(real); real.hide_render = True; p = V.piel(); ref = V.reflejos(); R.SEG = 96
t = R.objeto("tapa", R.si.tapa(R.numeros()), .1); t.data.materials.clear(); t.data.materials.append(V.material("tapa", Base_Color=TAPA, Metallic=1., Roughness=.06))
ex = [R.objeto("valvula", R.si.valvula(R.numeros()), .7, 64, False)] if hasattr(R.si, "valvula") else []     # anillo entre el vidrio y la tapa
for o in ex: o.data.materials.clear(); o.data.materials.append(V.material("valvula", Base_Color=PLASTICO, Roughness=.6))
print("TRIS", {o.name: sum(len(f.vertices) - 2 for f in o.data.polygons) for o in (p, t, *ref, *ex)})
for var, mez, fz, ext in (("android", 0, 1.3, "glb"), ("ios", 1, 1.3, "usdz")):
    V.vestir_reflejos(ref, mez); p.data.materials.clear(); p.data.materials.append(V.material(f"vidrio_{var}", V.pintar(f"vidrio_{var}", fotos, mez, fz), Roughness=.04, IOR=1.5)); V.exportar([p, *ref, t, *ex], V.SAL / f"{R.si.PREFIJO}_muestra.{ext}")
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "muestra_vidrio.blend"))
