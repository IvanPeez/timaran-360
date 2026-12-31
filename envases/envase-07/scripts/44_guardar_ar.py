"""Reune los modelos ligeros aprobados en un solo .blend, uno al lado del otro y con las texturas dentro.
Uso: blender -b --factory-startup --python envases/envase-07/scripts/44_guardar_ar.py -- --envase envase-07 --salida envase_v07.blend"""
import json, sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, m
f = ENV / "blender" / sys.argv[sys.argv.index("--salida") + 1]
if f.exists(): raise SystemExit(f"FALLO: {f.name} ya existe y no se sobrescribe")
bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
for k, c in enumerate(json.loads((ENV / "materiales.json").read_text(encoding="utf-8"))["variantes"]):
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ENV / "export" / "final" / f"envase_{c}_android.glb")); col = bpy.data.collections.new(c); bpy.context.scene.collection.children.link(col)
    for o in [o for o in bpy.data.objects if o not in antes]:
        for x in list(o.users_collection): x.objects.unlink(o)
        col.objects.link(o)
        if o.parent is None: o.location.x += k*m("ancho_maximo")*1.6
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(f)); print("OK", f.name, len(bpy.data.objects), "objetos")
