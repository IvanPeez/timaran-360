"""Reune los ocho GLB finales del Ibiza en un solo .blend: adelante con tapa, atras sin tapa. No sobrescribe versiones.
Uso: blender -b --factory-startup --python envases/envase-08/scripts/44_guardar_ar.py -- --envase envase-08 --salida envase_v05.blend"""
import json, sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM, crudo

f = ENV / "blender" / sys.argv[sys.argv.index("--salida") + 1]
if f.exists(): raise SystemExit(f"FALLO: {f.name} ya existe y no se sobrescribe")
bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"; paso = crudo("tapa_ancho_inferior")*1.4*MM
for k, c in enumerate(json.loads((ENV / "materiales.json").read_text(encoding="utf-8"))["variantes"]):
    for j, s in enumerate(("", "_sin-tapa")):
        antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ENV / "export" / "aprobado_v05" / f"ibiza_{c}{s}.glb")); col = bpy.data.collections.new(c + s); bpy.context.scene.collection.children.link(col)
        for o in [o for o in bpy.data.objects if o not in antes]:
            for x in list(o.users_collection): x.objects.unlink(o)
            col.objects.link(o)
            if o.parent is None: o.location.x += k*paso; o.location.y += j*paso
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(f)); print("OK", f.name, len(bpy.data.objects), "objetos", len(bpy.data.collections), "grupos")
