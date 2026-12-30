"""Pone la muestra de un envase redondo al lado de cada foto, con su camara, y revisa el USDZ. Deja hoja_comparacion.png y usdz.png en renders/<carpeta>.
Uso: blender -b --factory-startup --python envases/comun/redondo_12_comparar.py -- --envase envase-05 --archivo bala_muestra --carpeta fase2"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ENV, MM

arg = lambda k: sys.argv[sys.argv.index(k) + 1]
W, H = 900, 1600; SAL = ENV / "renders" / arg("--carpeta"); SAL.mkdir(parents=True, exist_ok=True); MOD = ENV / "export" / "muestra"


def escena(color):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = W, H; sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = color
    for x, e in ((-.3, 2), (.35, 3)): l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = .25, e; q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = (x, -.5, .35); q.rotation_euler = (Vector((0, 0, .06)) - q.location).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit, cd.sensor_height, cd.clip_start = "VERTICAL", 24, .005; return sc, cam


def leer(p):
    i = bpy.data.images.load(str(p)); i.colorspace_settings.name = "Non-Color"
    if tuple(i.size) != (W, H): i.scale(W, H)
    a = np.array(i.pixels[:], np.float32).reshape(H, W, 4)[::-1].copy(); bpy.data.images.remove(i); return a


def foto(sc, p): sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)
def una_cara():
    for m in bpy.data.materials: m.use_backface_culling = True


sc, cam = escena((.5, .48, .44, 1)); bpy.ops.import_scene.gltf(filepath=str(MOD / (arg("--archivo") + ".glb"))); una_cara(); F = []
for n, c in json.loads((ENV / "camaras.json").read_text(encoding="utf-8")).items():
    cam.data.lens = c["focal_px"]/H*24; d, u, f = (Vector(c[k]) for k in ("derecha", "arriba", "frente")); cam.matrix_world = Matrix.Translation(Vector(c["pos_mm"])*MM) @ Matrix((d, u, -f)).transposed().to_4x4()
    t = SAL / "tmp.png"; foto(sc, t); F += [leer(ENV / "referencias" / c["foto"])[240:1340, 230:710], leer(t)[240:1340, 230:710], np.ones((1100, 24, 4), np.float32)]; t.unlink()
o = np.concatenate(F[:-1], 1); i = bpy.data.images.new("o", o.shape[1], o.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(o[::-1].ravel()); i.filepath_raw = str(SAL / "hoja_comparacion.png"); i.file_format = "PNG"; i.save()
sc, cam = escena((.62, .6, .55, 1)); bpy.ops.wm.usd_import(filepath=str(MOD / (arg("--archivo") + ".usdz"))); una_cara(); bpy.context.view_layer.update()
ms = [o for o in bpy.data.objects if o.type == "MESH"]; P = np.array([o.matrix_world @ v.co for o in ms for v in o.data.vertices])/MM; print("USDZ min", P.min(0).round(1), "max", P.max(0).round(1), [o.name for o in ms])
cam.data.lens = 28; cam.location = (.09, -.17, .12); cam.rotation_euler = (Vector((0, 0, .055)) - cam.location).to_track_quat("-Z", "Y").to_euler(); foto(sc, SAL / "usdz.png"); print("OK", SAL)
