"""Reimporta los cuatro USDZ de iPhone, mide cada uno y los fotografia juntos.
Uso: blender -b --factory-startup --python envases/envase-02/scripts/43_revisar_usdz.py -- --envase envase-02"""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV
from pxr import Usd, UsdGeom
ESPERADAS = {"transparente": ["tapa", "tubo", "valvula", "vidrio"]}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for k, c in enumerate(("transparente", "dorado", "rojo", "negro")):
    antes = set(bpy.data.objects); bpy.ops.wm.usd_import(filepath=str(ENV / "export" / "muestra" / f"rassas_{c}.usdz")); nuevos = [o for o in bpy.data.objects if o not in antes]; bpy.context.view_layer.update()
    ms = [o for o in nuevos if o.type == "MESH"]; P = np.array([o.matrix_world @ v.co for o in ms for v in o.data.vertices])*1000; tx = {n.image.name: (tuple(n.image.size), n.image.has_data) for o in ms for s in o.material_slots for n in s.material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
    esc = Usd.Stage.Open(str(ENV / "export" / "muestra" / f"rassas_{c}.usdz")); mallas = {p.GetName(): UsdGeom.Mesh(p).GetDoubleSidedAttr().Get() for p in esc.Traverse() if p.IsA(UsdGeom.Mesh)}
    print("USDZ", c, "OK" if sorted(mallas) == ESPERADAS.get(c, ["tapa", "vidrio"]) else "FALLO: faltan piezas", "doble cara", mallas)
    print("USDZ", c, "min", P.min(0).round(1), "max", P.max(0).round(1), sorted(o.name for o in ms), tx)
    for o in nuevos:
        if o.parent is None: o.location.x += (k - 1.5)*.1
for m in bpy.data.materials: m.use_backface_culling = True                  # como en el iPhone: solo la cara de afuera
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.8, .8, .78, 1)
for x, e in ((-.3, 3), (.35, 5)):
    l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = .25, e; q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = (x, -.5, .35); q.rotation_euler = (Vector((0, 0, .06)) - q.location).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens, cd.clip_start = 70, .01; cam.location = (.25, -.75, .2); cam.rotation_euler = (Vector((0, 0, .065)) - cam.location).to_track_quat("-Z", "Y").to_euler()
r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = 1600, 760; sc.view_settings.view_transform = "Standard"; r.filepath = str(ENV / "renders" / "fase5" / "iphone_usdz.png"); bpy.ops.render.render(write_still=True)
