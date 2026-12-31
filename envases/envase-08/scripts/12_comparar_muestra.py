"""Pone el USDZ de la muestra junto a la foto de frente, con su camara y un fondo de los mismos tonos, y saca una vista con tapa.
Uso: blender -b --factory-startup --python envases/envase-08/scripts/12_comparar_muestra.py -- --envase envase-08"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM

W, H = 900, 1600; SAL = ENV / "renders" / "fase2"; SAL.mkdir(parents=True, exist_ok=True); MOD = ENV / "export" / "muestra"
PARED, MESA = (156, 154, 141), (209, 207, 194)                         # tonos leidos en la foto; el fondo solo sirve para juzgar el color
lin = lambda c: tuple((x/255/12.92 if x/255 <= .04045 else ((x/255 + .055)/1.055)**2.4) for x in c) + (1,)


def plano(n, puntos, color):
    me = bpy.data.meshes.new(n); me.from_pydata([[x*MM for x in p] for p in puntos], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o)
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e, s = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial"); e.inputs[0].default_value = lin(color); nt.links.new(e.outputs[0], s.inputs[0]); me.materials.append(m)


def leer(p): i = bpy.data.images.load(str(p)); i.colorspace_settings.name = "Non-Color"; a = np.array(i.pixels[:], np.float32).reshape(H, W, 4)[::-1].copy(); bpy.data.images.remove(i); return a


c = json.loads((ENV / "camaras.json").read_text(encoding="utf-8"))["frente"]; F = [leer(ENV / "referencias" / c["foto"])]
for archivo in ("ibiza_muestra_sin-tapa.usdz", "ibiza_muestra.usdz"):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = W, H; sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .55, .55, 1)
    for x, e in ((-.3, 3), (.35, 2)): l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = .25, e; q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = (x, -.5, .45); q.rotation_euler = (Vector((0, 0, .09)) - q.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.wm.usd_import(filepath=str(MOD / archivo))
    for m in bpy.data.materials: m.use_backface_culling = True
    bpy.context.view_layer.update(); P = np.array([o.matrix_world @ v.co for o in bpy.data.objects if o.type == "MESH" for v in o.data.vertices])/MM; print("USDZ", archivo, "min", P.min(0).round(1), "max", P.max(0).round(1))
    plano("mesa", [(-900, -900, -.2), (900, -900, -.2), (900, 160, -.2), (-900, 160, -.2)], MESA); plano("pared", [(-900, 160, -.2), (900, 160, -.2), (900, 160, 900), (-900, 160, 900)], PARED)
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit, cd.sensor_height, cd.clip_start, cd.lens = "VERTICAL", 24, .005, c["focal_px"]/H*24
    d, u, f = (Vector(c[k]) for k in ("derecha", "arriba", "frente")); cam.matrix_world = Matrix.Translation(Vector(c["pos_mm"])*MM) @ Matrix((d, u, -f)).transposed().to_4x4()
    t = SAL / "tmp.png"; r.filepath = str(t); bpy.ops.render.render(write_still=True); F.append(leer(t)); t.unlink()
o = np.concatenate([a[60:1300, 440:900] for a in F], 1); i = bpy.data.images.new("o", o.shape[1], o.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(o[::-1].ravel()); i.filepath_raw = str(SAL / "hoja_comparacion.png"); i.file_format = "PNG"; i.save(); print("OK hoja")
