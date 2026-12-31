"""Reimporta los USDZ de iPhone de todos los colores, comprueba piezas y medidas, y los fotografia juntos.
Uso: blender -b --factory-startup --python envases/envase-07/scripts/43_revisar_usdz.py -- --envase envase-07"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, crudo
from pxr import Usd, UsdGeom
VAR = json.loads((ENV / "materiales.json").read_text(encoding="utf-8"))["variantes"]; mal = 0
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for k, c in enumerate(VAR):
    f = str(ENV / "export" / "muestra" / f"vale50_{c}.usdz"); antes = set(bpy.data.objects); bpy.ops.wm.usd_import(filepath=f); nuevos = [o for o in bpy.data.objects if o not in antes]; bpy.context.view_layer.update()
    P = np.array([o.matrix_world @ v.co for o in nuevos if o.type == "MESH" for v in o.data.vertices])*1000; med = P.max(0) - P.min(0)
    esc = Usd.Stage.Open(f); mallas = sorted(p.GetName().split("_")[0] for p in esc.Traverse() if p.IsA(UsdGeom.Mesh))
    ok = mallas == ["tapa", "tubo", "valvula", "vidrio"] and np.allclose(med[[0, 2]], (crudo("ancho_maximo"), crudo("alto_total_con_tapa")), atol=.1) and abs(P.min(0)[2]) < .05; mal += not ok
    print("USDZ", "OK" if ok else "FALLO", c, "mm", med.round(1), mallas)
    for o in nuevos:
        if o.parent is None: o.location.x += (k - (len(VAR) - 1)/2)*.07
for m in bpy.data.materials: m.use_backface_culling = True                  # como en el iPhone: solo la cara de afuera
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .6, .55, 1)
for x, e in ((-.3, 3), (.35, 5)):
    l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = .25, e; q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = (x, -.5, .35); q.rotation_euler = (Vector((0, 0, .05)) - q.location).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens, cd.clip_start = 70, .01; cam.location = (0, -1.0, .3); cam.rotation_euler = (Vector((0, 0, .048)) - cam.location).to_track_quat("-Z", "Y").to_euler()
r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = 2000, 560; sc.view_settings.view_transform = "Standard"; r.filepath = str(ENV / "renders" / "fase5" / "iphone_colores.png"); bpy.ops.render.render(write_still=True)
print("REVISION", "FALLO" if mal else "OK")
