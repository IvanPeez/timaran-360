"""Vistas extra de la fase 3: tres cuartos, tapa, panel, interior y base.
Uso: blender -b blender/envase_trabajo.blend --python scripts/21_render_detalle.py"""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import RAIZ
SAL = RAIZ / "renders" / "fase3"; SAL.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.cycles.transparent_max_bounces = 24
sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("g"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .62, .62, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .6
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 70; cd.clip_start = .005


def luz(p, t, e):
    l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = t, e
    o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = p
    o.rotation_euler = (Vector((0, 0, .06)) - o.location).to_track_quat("-Z", "Y").to_euler()


luz((-.25, -.2, .25), .10, 1.6); luz((.3, -.1, .12), .15, .5); luz((.05, .3, .25), .15, 1.0); luz((0, -.1, -.3), .2, .5)


def foto(n, pos, a, lente=70, res=(900, 1100)):
    cam.location = pos; cd.lens = lente
    cam.rotation_euler = (Vector(a) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = str(SAL / f"{n}.png"); bpy.ops.render.render(write_still=True); print("OK", n)


foto("tres_cuartos", (.20, -.30, .16), (0, 0, .052), 75)
foto("detalle_tapa", (.10, -.16, .20), (0, 0, .097), 110, (900, 900))
foto("detalle_panel", (.09, -.20, .10), (0, 0, .046), 100, (1100, 800))
# interior: vidrio translucido simple, solo para revisar las piezas
v = bpy.data.objects["vidrio"]; mt = bpy.data.materials.new("revisar"); mt.use_nodes = True
b = mt.node_tree.nodes["Principled BSDF"]; b.inputs["Alpha"].default_value = .16; b.inputs["Base Color"].default_value = (.35, .4, .9, 1); b.inputs["Roughness"].default_value = .3
v.data.materials[0] = mt
for n, c in (("valvula", (.8, .25, .1, 1)), ("tubo", (.9, .5, .1, 1))):
    bpy.data.objects[n].data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
foto("interior", (0, -.42, .06), (0, 0, .054), 95)
foto("base", (.04, -.10, -.26), (0, 0, .01), 85, (1100, 800))
