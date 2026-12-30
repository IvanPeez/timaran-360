"""Fase 5 de un envase redondo: version ligera, un GLB y un USDZ por color de materiales.json, en export/final.
Uso: blender -b --factory-startup --python envases/comun/redondo_41_exportar.py -- --envase envase-05
Con --colores celeste,naranja hace solo esos. Los que traen "cuerpo" en materiales.json van pintados: vidrio opaco y tapa, sin interior ni texturas.
Despues: node envases/comun/optimizar.mjs envase-05 bala [celeste,naranja]"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ENV, crudo
import redondo as R, redondo_vidrio as V

SAL = ENV / "export" / "final"; V.TX = SAL / "texturas"; VAR = json.loads((ENV / "materiales.json").read_text(encoding="utf-8"))["variantes"]
if "--colores" in sys.argv: VAR = {c: VAR[c] for c in sys.argv[sys.argv.index("--colores") + 1].split(",")}
PIN = {c: x for c, x in VAR.items() if "cuerpo" in x}; VAR = {c: x for c, x in VAR.items() if c not in PIN}
PLASTICO, RUG_MIN = (.40, .41, .41, 1), .05                             # valvula y tubo opacos: el visor no refracta; brillo minimo de la tapa
bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
D = R.numeros()
if PIN:
    d = {**D, "base_radio": D.get("base_radio_pintado", D["base_radio"])}; R.SEG = 96; cu, ta = R.objeto("vidrio", R.si.vidrio(d), .5), R.objeto("tapa", R.si.tapa(d), .1); objs = [cu, ta]
    if hasattr(R.si, "valvula"):                                       # anillo metalico a la vista entre el cuerpo y la tapa
        c, m, r = json.loads((ENV / "materiales.json").read_text(encoding="utf-8"))["anillo"]; an = R.objeto("valvula", R.si.valvula(d), .5, 64, False); an.data.materials.clear(); an.data.materials.append(V.material("anillo_metal", Base_Color=(*c, 1), Metallic=float(m), Roughness=r)); objs.append(an)
    for o in objs: o.data.name = o.name
    print("TRIS pintados", sum(len(f.vertices) - 2 for o in objs for f in o.data.polygons))
    for c, x in PIN.items():
        for o, k in ((cu, "cuerpo"), (ta, "tapa")): o.data.materials.clear(); o.data.materials.append(V.material(f"{k}_{c}", Base_Color=(*x[k][0], 1), Metallic=float(x[k][1]), Roughness=max(x[k][2], RUG_MIN)))
        for q in ("android.glb", "ios.usdz"): V.exportar(objs, SAL / f"envase_{c}_{q}")
    for o in objs: bpy.data.objects.remove(o)
if not VAR: sys.exit()
real, _ = V.real(True); fotos = V.hornear(real, vistas=("frente", "base", "fondo")); bpy.data.objects.remove(real); fotos["estrias"] = V.franja(fotos["frente"])
if V.ABANICO["fondo"]: fotos["fondo"] = V.emparejar(fotos["fondo"], V.ABANICO["fondo"])
real, _ = V.real(); fotos.update(V.hornear(real, vistas=("frente",), anillos=True)); bpy.data.objects.remove(real)          # la piel va sin el hoyo: el hoyo es una pieza aparte
es, fo, p, ref = V.estrias(fotos["estrias"]), V.fondo(), V.piel(), V.reflejos(); R.SEG = 96; t = R.objeto("tapa", R.si.tapa(D), .1)
va = R.objeto("valvula", [q for q in crudo("valvula_perfil") if q[1] < D["alto_vidrio"] - D["pared_alta"]], .5, 24); tu = R.barrer("tubo", R.curva(crudo("tubo_recorrido"), 32), D["tubo_diametro"]/2, .7, 10)
if hasattr(R.si, "valvula"):                                           # anillo de la valvula a la vista entre el vidrio y la tapa
    an = R.objeto("anillo", R.si.valvula(D), .5, 64, False); bpy.ops.object.select_all(action="DESELECT"); an.select_set(True); va.select_set(True); bpy.context.view_layer.objects.active = va; bpy.ops.object.join()
pl = V.material("plastico", Base_Color=PLASTICO, Roughness=.3); objs = [es, fo, p, *ref, t, va, tu]
for o in (va, tu): o.data.materials.clear(); o.data.materials.append(pl)
for o in objs: o.data.name = o.name
n = {o.name: sum(len(f.vertices) - 2 for f in o.data.polygons) for o in objs}; print("TRIS", sum(n.values()), n)
MT = {c: V.material("tapa_" + c, Base_Color=(*x["tapa"][0], 1), Metallic=float(x["tapa"][1]), Roughness=max(x["tapa"][2], RUG_MIN)) for c, x in VAR.items()}
for v, mez, ext in (("android", 0, "glb"), ("ios", 1, "usdz")):
    V.vestir_reflejos(ref, mez); m = V.material(f"vidrio_{v}", V.pintar(f"vidrio_{v}", fotos, mez, 1.3), Roughness=.04, IOR=1.5)
    for o in (es, fo, p): o.data.materials.clear(); o.data.materials.append(m)
    for c in VAR: t.data.materials.clear(); t.data.materials.append(MT[c]); V.exportar(objs, SAL / f"envase_{c}_{v}.{ext}")
