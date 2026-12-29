"""Fase 3: vistas grises de detalle y, con "vidrio_", vidrio con refraccion desde la camara de cada foto, al lado de la foto.
Uso: blender -b envases/envase-04/blender/envase_trabajo.blend --python envases/envase-04/scripts/21_render_detalle.py -- --envase envase-04 --vista vidrio_frente
Vistas: tres_cuartos boquilla base_gris vidrio_frente vidrio_atras vidrio_lado_izquierdo vidrio_lado_derecho vidrio_arriba vidrio_base (varias, separadas por coma)"""
import json, os, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM
SAL = ENV / "renders" / "fase3"; SAL.mkdir(parents=True, exist_ok=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.view_settings.view_transform = "Standard"; c = sc.cycles
p = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA"):
    try: p.compute_device_type = t; p.get_devices()
    except TypeError: continue
    if any(x.type == t for x in p.devices):
        for x in p.devices: x.use = x.type == t
        c.device = "GPU"; break
c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces = 96, True, 96, 96
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = .005
w = bpy.data.worlds.new("g"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
CAM = json.loads((ENV / "camaras.json").read_text(encoding="utf-8")); GRIS = {"tres_cuartos": ((.2, -.32, .17), (0, 0, .05), 85, (900, 1200)), "boquilla": ((.05, -.14, .115), (0, 0, .076), 100, (1000, 900)), "base_gris": ((.05, -.10, -.20), (0, 0, .012), 95, (1100, 800))}


def luz(q, t, e): l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = t, e; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = q; o.rotation_euler = (Vector((0, 0, .05)) - o.location).to_track_quat("-Z", "Y").to_euler(); return o


def leer(q): i = bpy.data.images.load(str(q)); i.colorspace_settings.name = "Non-Color"; x, y = i.size; a = np.array(i.pixels[:], np.float32).reshape(y, x, 4); bpy.data.images.remove(i); return a


def cristal():
    m = bpy.data.materials.new("cristal"); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); g, s = n.nodes.new("ShaderNodeBsdfGlass"), n.nodes.new("ShaderNodeOutputMaterial")
    g.inputs["IOR"].default_value = 1.5; g.inputs["Roughness"].default_value = 0; g.inputs["Color"].default_value = (.985, .993, .991, 1); n.links.new(g.outputs[0], s.inputs[0]); return m


def mesa(m):
    """Mesa clara y pared mas oscura detras, como en las fotos."""
    for n, v, col in (("mesa", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], (.62, .60, .55)),):
        me = bpy.data.meshes.new(n); me.from_pydata([tuple(m @ Vector((x*.35, y*.35, -.0002))) for x, y, _ in v], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o)
        k = bpy.data.materials.new(n); k.use_nodes = True; k.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*col, 1); k.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .6; me.materials.append(k); return o


for n in sys.argv[sys.argv.index("--vista") + 1].split(","):
    quitar = []; sc.render.filepath = str(SAL / f"{n}.png")
    if n in GRIS:
        q, a, l, res = GRIS[n]; bg.inputs[0].default_value = (.62, .62, .62, 1); bg.inputs[1].default_value = .6; quitar += [luz((-.25, -.2, .25), .08, 1.8), luz((.3, -.1, .15), .12, .5), luz((-.3, .05, -.12), .06, 1.2)]
        cam.location = q; cd.sensor_fit, cd.sensor_width, cd.lens = "AUTO", 36, l; cam.rotation_euler = (Vector(a) - cam.location).to_track_quat("-Z", "Y").to_euler(); sc.render.resolution_x, sc.render.resolution_y = res; bpy.ops.render.render(write_still=True)
    else:
        k = CAM[n[7:]]; o = bpy.data.objects["vidrio"]; o.data.materials.clear(); o.data.materials.append(cristal()); r, u, f = (Vector(k[x]) for x in ("derecha", "arriba", "frente")); cam.matrix_world = Matrix.Translation(Vector(k["pos_mm"])*MM) @ Matrix((r, u, -f)).transposed().to_4x4()
        cd.sensor_fit, cd.sensor_height, cd.lens = "VERTICAL", 24, k["focal_px"]/1600*24; bg.inputs[1].default_value = 1; plano = n in ("vidrio_arriba", "vidrio_base")
        if plano: bg.inputs[0].default_value = (.60, .57, .53, 1)
        else:                                                    # de abajo hacia arriba: mesa, pared beige oscura y pared clara
            N, L = nt.nodes.new, nt.links.new; tc, se, mr, ra = (N("ShaderNode" + x) for x in ("TexCoord", "SeparateXYZ", "MapRange", "ValToRGB")); mr.inputs[1].default_value = -1; L(tc.outputs["Generated"], se.inputs[0]); L(se.outputs["Z"], mr.inputs[0]); L(mr.outputs[0], ra.inputs[0]); L(ra.outputs[0], bg.inputs[0])
            e = ra.color_ramp.elements; e[0].position, e[0].color = .42, (.60, .57, .52, 1); e[1].position, e[1].color = .47, (.24, .22, .18, 1); x = e.new(.60); x.color = (.27, .25, .21, 1); x = e.new(.66); x.color = (.50, .49, .54, 1); x = e.new(.9); x.color = (.16, .16, .17, 1); quitar.append(mesa(Matrix()))
        quitar += [luz((.05, .1, .45), .05, 1.2), luz((-.15, -.1, .45), .05, 1.2)]; sc.render.resolution_x, sc.render.resolution_y = 900, 1600; bpy.ops.render.render(write_still=True)
        a = np.concatenate([leer(ENV / "referencias" / k["foto"]), leer(SAL / f"{n}.png")], 1); a = a[600:1100] if plano else a[380:1520]
        i = bpy.data.images.new("x", a.shape[1], a.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(a.ravel()); i.filepath_raw = str(SAL / f"{n}.png"); i.file_format = "PNG"; i.save()
        for l in list(bg.inputs[0].links): nt.links.remove(l)
    for o in quitar: bpy.data.objects.remove(o)
    print("OK", n)
