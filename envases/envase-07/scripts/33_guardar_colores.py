"""Fase 4: guarda en un solo .blend el envase en todos los colores, uno al lado del otro.
Uso: blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/33_guardar_colores.py -- --envase envase-07 --salida envase_v06.blend"""
import importlib.util, json, sys
from pathlib import Path
import bpy
AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
import vale
_e = importlib.util.spec_from_file_location("mat", AQUI / "30_materiales.py"); M = importlib.util.module_from_spec(_e); _e.loader.exec_module(M)
f = vale.comun.RAIZ / "blender" / sys.argv[sys.argv.index("--salida") + 1]
if f.exists(): raise SystemExit(f"FALLO: {f.name} ya existe y no se sobrescribe")
piezas = ("vidrio", "tapa", "valvula", "tubo"); paso = vale.comun.m("ancho_maximo")*1.6; todos = json.loads(M.FICHA.read_text(encoding="utf-8"))["variantes"]
for k, color in enumerate(todos):
    M.variante(color); col = bpy.data.collections.new(color); bpy.context.scene.collection.children.link(col); mats = {}
    for n in piezas:
        o = bpy.data.objects[n].copy(); o.data = o.data.copy(); o.name = f"{n}_{color}"; o.location.x += k*paso; col.objects.link(o)
        for i, mt in enumerate(o.data.materials):
            if mt.name not in mats: mats[mt.name] = mt.copy(); mats[mt.name].name = f"{mt.name}_{color}"
            o.data.materials[i] = mats[mt.name]
for n in piezas: bpy.data.objects.remove(bpy.data.objects[n])
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(f)); print("OK", f.name, len(bpy.data.objects), "objetos")
