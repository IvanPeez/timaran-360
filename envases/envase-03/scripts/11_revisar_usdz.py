"""Reimporta el USDZ de la muestra, lo mide y lo fotografia por delante y por detras, solo con la cara de afuera, como en el iPhone.
Uso: blender -b --factory-startup --python envases/envase-03/scripts/11_revisar_usdz.py -- --envase envase-03"""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; bpy.ops.wm.usd_import(filepath=str(ENV / "export" / "muestra" / "corrugado_muestra.usdz")); bpy.context.view_layer.update()
ms = [o for o in bpy.data.objects if o.type == "MESH"]; P = np.array([o.matrix_world @ v.co for o in ms for v in o.data.vertices])*1000
print("USDZ min", P.min(0).round(1), "max", P.max(0).round(1), [o.name for o in ms], [(i.name, tuple(i.size)) for i in bpy.data.images if i.size[0]])
for m in bpy.data.materials: m.use_backface_culling = True
raiz = [o for o in bpy.data.objects if o.parent is None]; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .6, .55, 1)
for x, e in ((-.3, 3), (.35, 5)):
    l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = .25, e; q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = (x, -.5, .35); q.rotation_euler = (Vector((0, 0, .06)) - q.location).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens, cd.clip_start = 70, .01; r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = 700, 1000; sc.view_settings.view_transform = "Standard"
SAL = ENV / "renders" / "fase2"; SAL.mkdir(parents=True, exist_ok=True)
for n, p in (("frente", (.12, -.36, .13)), ("atras", (.12, .36, .13))): cam.location = p; cam.rotation_euler = (Vector((0, 0, .05)) - cam.location).to_track_quat("-Z", "Y").to_euler(); r.filepath = str(SAL / f"usdz_{n}.png"); bpy.ops.render.render(write_still=True)
