"""Fase 3: renders con refraccion real. "foto_*" usa la camara de cada foto y queda al lado de ella.
Uso: blender -b envases/envase-05/blender/envase_trabajo.blend --python envases/comun/redondo_21_render.py -- --envase envase-05 [--vistas foto_frente,base]"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ENV, MM, crudo
import redondo_vidrio as V

SAL = ENV / "renders" / "fase3"; SAL.mkdir(parents=True, exist_ok=True); H = crudo("alto_total_con_tapa")*MM; C = json.loads((ENV / "camaras.json").read_text(encoding="utf-8"))
VISTAS = {"tres_cuartos": ((.16, -.30, .17), (0, 0, H*.48), 62, (900, 1300)), "base": ((.04, -.09, -.15), (0, 0, .006), 85, (1100, 900)), "detalle_base": ((.02, -.17, .065), (0, 0, .010), 150, (1100, 900)), "valvula": ((.02, -.17, .085), (0, 0, H*.62), 150, (1100, 900))}
QUE = sys.argv[sys.argv.index("--vistas") + 1].split(",") if "--vistas" in sys.argv else [*VISTAS, *("foto_" + n for n in C)]
sc = bpy.context.scene; V.gpu(); sc.view_settings.view_transform = "Standard"; c = sc.cycles; c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces = 96, True, 24, 24


def plastico(n, **k):
    mt = bpy.data.materials.new(n); mt.use_nodes = True
    for a, b in k.items(): mt.node_tree.nodes["Principled BSDF"].inputs[a.replace("_", " ")].default_value = b
    return mt


for n, m in {"vidrio": V.cristal(), "tapa": plastico("t", Base_Color=(.012, .012, .42, 1), Metallic=1., Roughness=.06), "valvula": plastico("va", Base_Color=(.9, .9, .92, 1), Roughness=.3, Transmission_Weight=.7), "tubo": plastico("tu", Base_Color=(.93, .93, .95, 1), Roughness=.25, Transmission_Weight=.8)}.items():
    d = bpy.data.objects[n].data; d.materials.clear(); d.materials.append(m)
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, -.0001)); mesa = bpy.context.object; mesa.data.materials.append(plastico("mesa", Base_Color=(.62, .60, .56, 1), Roughness=.5))
w = bpy.data.worlds.new("g"); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes.new, nt.links.new; tc, se, ra = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeValToRGB")
L(tc.outputs["Generated"], se.inputs[0]); L(se.outputs["Y"], ra.inputs[0]); L(ra.outputs[0], nt.nodes["Background"].inputs[0]); e = ra.color_ramp.elements; e[0].position, e[0].color = .0, (.16, .16, .17, 1); e[1].position, e[1].color = .7, (.55, .56, .55, 1)
for q, t, p in (((-.25, -.12, .4), .09, .75), ((.22, -.2, .4), .07, .6), ((.1, .3, .35), .15, .7)):
    l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = t, p; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = q; o.rotation_euler = (Vector((0, 0, .05)) - o.location).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = .005


def leer(p): i = bpy.data.images.load(str(p)); i.colorspace_settings.name = "Non-Color"; x, y = i.size; a = np.array(i.pixels[:], np.float32).reshape(y, x, 4); bpy.data.images.remove(i); return a


for n in QUE:
    k = C.get(n[5:]) if n.startswith("foto_") else None; mesa.hide_render = "base" in n and n != "detalle_base"; cd.sensor_fit = "VERTICAL" if k else "AUTO"; f = SAL / f"{n}.png"; sc.render.filepath = str(f)
    if k: r, u, a = (Vector(k[x]) for x in ("derecha", "arriba", "frente")); cam.matrix_world = Matrix.Translation(Vector(k["pos_mm"])*MM) @ Matrix((r, u, -a)).transposed().to_4x4(); cd.sensor_height, cd.lens = 24, k["focal_px"]/1600*24; sc.render.resolution_x, sc.render.resolution_y = 900, 1600
    else: q, a, cd.lens, (sc.render.resolution_x, sc.render.resolution_y) = VISTAS[n]; cam.location = q; cam.rotation_euler = (Vector(a) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)
    if k: a = np.concatenate([leer(ENV / "referencias" / k["foto"]), leer(f)], 1)[250:1400] if n != "foto_base" else np.concatenate([leer(ENV / "referencias" / k["foto"]), leer(f)], 1)[450:1200]; i = bpy.data.images.new("x", a.shape[1], a.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(a.ravel()); i.filepath_raw = str(f); i.file_format = "PNG"; i.save()
    print("OK", n)
