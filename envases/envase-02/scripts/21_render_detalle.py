"""Fase 3: vistas de detalle. Las que llevan "vidrio_" usan vidrio con refraccion y la camara de esa foto, al lado de la foto.
Uso: blender -b envases/envase-02/blender/envase_trabajo.blend --python envases/envase-02/scripts/21_render_detalle.py -- --envase envase-02 [--vista tapa_s]"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM
SOLO = sys.argv[sys.argv.index("--vista") + 1] if "--vista" in sys.argv else None
SAL = ENV / "renders" / "fase3"; SAL.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.view_settings.view_transform = "Standard"; c = sc.cycles
p = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA"):
    try: p.compute_device_type = t; p.get_devices()
    except TypeError: continue
    if any(x.type == t for x in p.devices):
        for x in p.devices: x.use = x.type == t
        c.device = "GPU"; break
c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces = 96, True, 24, 24
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = .005
w = bpy.data.worlds.new("g"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.62, .62, .62, 1); bg.inputs[1].default_value = .7


def luz(q, t, e):
    l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = t, e; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = q
    o.rotation_euler = (Vector((0, 0, .06)) - o.location).to_track_quat("-Z", "Y").to_euler()


def material(n, vidrio=False, **k):
    mt = bpy.data.materials.new(n); mt.use_nodes = True; nt = mt.node_tree
    if vidrio:
        nt.nodes.clear(); g, s = nt.nodes.new("ShaderNodeBsdfGlass"), nt.nodes.new("ShaderNodeOutputMaterial"); g.inputs["IOR"].default_value = 1.5; g.inputs["Roughness"].default_value = 0
        g.inputs["Color"].default_value = (.988, .993, .992, 1); nt.links.new(g.outputs[0], s.inputs[0]); return mt
    for a, b in k.items(): nt.nodes["Principled BSDF"].inputs[a.replace("_", " ")].default_value = b
    return mt


def real():
    ms = {"vidrio": material("v", True), "tapa": material("t", Base_Color=(.05, .047, .05, 1), Metallic=1., Roughness=.18), "valvula": material("va", Base_Color=(.9, .9, .92, 1), Roughness=.3, Transmission_Weight=.7),
          "tubo": material("tu", Base_Color=(.95, .95, .97, 1), Roughness=.2, Transmission_Weight=.8)}
    for n, x in ms.items(): bpy.data.objects[n].data.materials.clear(); bpy.data.objects[n].data.materials.append(x)


def render(n, res): sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = str(SAL / f"{n}.png"); bpy.ops.render.render(write_still=True); print("OK", n)


def leer(q): i = bpy.data.images.load(str(q)); i.colorspace_settings.name = "Non-Color"; x, y = i.size; a = np.array(i.pixels[:], np.float32).reshape(y, x, 4); bpy.data.images.remove(i); return a


V = {"tres_cuartos": ((.24, -.32, .17), (0, 0, .066), 70, (900, 1200)), "tapa_s": ((.24, -.02, .125), (0, 0, .119), 120, (1000, 900)), "tapa_arriba": ((.09, -.13, .25), (0, 0, .122), 100, (1000, 900)),
     "base": ((.05, -.10, -.22), (0, 0, .01), 75, (1100, 800))}
if SOLO in V or not SOLO:
    luz((-.25, -.2, .25), .10, 1.6); luz((.3, -.1, .15), .12, .7); luz((.05, .3, .25), .15, 1.0); luz((0, -.1, -.3), .2, .5)
    for n, (q, a, l, res) in V.items():
        if SOLO and n != SOLO: continue
        cam.location = q; cd.lens = l; cam.rotation_euler = (Vector(a) - cam.location).to_track_quat("-Z", "Y").to_euler(); render(n, res)
C = json.loads((ENV / "camaras.json").read_text(encoding="utf-8"))
for n in ("frente", "lado_derecho", "base"):
    if SOLO and SOLO != "vidrio_" + n: continue
    real(); k = C[n]; bg.inputs[0].default_value = (.66, .64, .60, 1); bg.inputs[1].default_value = 1
    r, u, f = (Vector(k[x]) for x in ("derecha", "arriba", "frente")); cam.matrix_world = Matrix.Translation(Vector(k["pos_mm"])*MM) @ Matrix((r, u, -f)).transposed().to_4x4()
    cd.sensor_fit, cd.sensor_height, cd.lens = "VERTICAL", 24, k["focal_px"]/1600*24; luz((.05, .1, .45), .05, 1.2); luz((-.15, -.1, .45), .05, 1.2)
    # pared oscura arriba, para que se noten los filos
    nt = w.node_tree; N, L = nt.nodes.new, nt.links.new; tc, se, ra = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeValToRGB"); mr = N("ShaderNodeMapRange"); mr.inputs[1].default_value = -1
    L(tc.outputs["Generated"], se.inputs[0]); L(se.outputs["Z"], mr.inputs[0]); L(mr.outputs[0], ra.inputs[0]); L(ra.outputs[0], bg.inputs[0])
    e = ra.color_ramp.elements; e[0].position, e[0].color = .56, (.66, .64, .60, 1); e[1].position, e[1].color = .85, (.12, .12, .13, 1)
    render("vidrio_" + n, (900, 1600)); a = np.concatenate([leer(ENV / "referencias" / k["foto"]), leer(SAL / f"vidrio_{n}.png")], 1)
    i = bpy.data.images.new("x", a.shape[1], a.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(a.ravel()); i.filepath_raw = str(SAL / f"vidrio_{n}.png"); i.file_format = "PNG"; i.save()
