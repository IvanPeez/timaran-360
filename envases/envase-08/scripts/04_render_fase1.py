"""Renders grises que no tienen foto: con la tapa puesta, desde arriba, desde abajo, sin tapa y en corte.
Uso: blender -b envases/envase-08/blender/envase_trabajo.blend --python envases/envase-08/scripts/04_render_fase1.py -- --envase envase-08"""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, m

sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 700, 1100
sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("gris"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.4, .4, .4, 1)
H = m("alto_total_con_tapa"); C = Vector((0, 0, H/2)); SAL = ENV/"renders"/"fase1"; SAL.mkdir(parents=True, exist_ok=True)
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type = "ORTHO"; cd.ortho_scale = H*1.2
for x, y, z, e in ((-2, -2.5, 2.5, 3), (2.5, -1, 1, .8), (0, -1.5, -2, .35)):
    l = bpy.data.lights.new("l", "AREA"); l.energy, l.size = e, H; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o)
    o.location = C + Vector((x, y, z))*H; o.rotation_euler = (C - o.location).to_track_quat("-Z", "Y").to_euler()
L = H*4
for n, dire, tapa, corte in (("tapada_frente", (0, -1, 0), True, False), ("tapada_tres_cuartos", (.5, -1, .5), True, False), ("tapada_abajo", (.4, -1, -.8), True, False), ("destapada_tres_cuartos", (.5, -1, .5), False, False), ("corte", (0, -1, 0), True, True)):
    d = Vector(dire).normalized(); cam.location = C + d*L; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cd.clip_start = L if corte else .01; bpy.data.objects["tapa"].hide_render = not tapa                    # el corte empieza a ver justo en el eje
    sc.render.filepath = str(SAL/f"{n}.png"); bpy.ops.render.render(write_still=True); print("OK", n)
