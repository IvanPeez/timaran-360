"""Renders grises con la camara de cada foto y comparacion: foto | render | contorno del modelo sobre la foto.
Uso: blender -b envases/<id>/blender/envase_trabajo.blend --python envases/comun/03_comparar.py -- --envase <id> --carpeta fase1 [--vista frente]"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ENV, MM

W, H = 900, 1600
SAL = ENV / "renders" / sys.argv[sys.argv.index("--carpeta") + 1]
SOLO = sys.argv[sys.argv.index("--vista") + 1] if "--vista" in sys.argv else None
SAL.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("gris"); sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .35, .35, 1)


def luz(cam, derecha, arriba, atras, tam, watts):
    l = bpy.data.lights.new("luz", "AREA"); l.size, l.energy = tam, watts
    o = bpy.data.objects.new("luz", l); sc.collection.objects.link(o)
    b = cam.matrix_world.to_3x3()
    c = Vector((0, 0, .055))
    o.location = c + b @ Vector((derecha, arriba, atras))
    o.rotation_euler = (c - o.location).to_track_quat("-Z", "Y").to_euler()
    return o


def leer(p):
    i = bpy.data.images.load(str(p)); i.colorspace_settings.name = "Non-Color"
    a = np.array(i.pixels[:], np.float32).reshape(H, W, 4)[::-1].copy()
    bpy.data.images.remove(i); return a


def guardar(a, p):
    h, w_ = a.shape[:2]
    i = bpy.data.images.new("x", w_, h); i.colorspace_settings.name = "Non-Color"
    i.pixels = a[::-1].ravel(); i.filepath_raw = str(p); i.file_format = "PNG"; i.save()
    bpy.data.images.remove(i)


for n, c in json.loads((ENV / "camaras.json").read_text(encoding="utf-8")).items():
    if SOLO and n != SOLO: continue
    cd = bpy.data.cameras.new(n); cam = bpy.data.objects.new("cam_" + n, cd); sc.collection.objects.link(cam)
    cd.sensor_fit, cd.sensor_height, cd.clip_start = "VERTICAL", 24, .005
    cd.lens = c["focal_px"] / H * 24
    r, u, f = (Vector(c[k]) for k in ("derecha", "arriba", "frente"))
    cam.matrix_world = Matrix.Translation(Vector(c["pos_mm"]) * MM) @ Matrix((r, u, -f)).transposed().to_4x4()
    sc.camera = cam
    bpy.context.view_layer.update()
    if "tapa_en_mesa_mm" in c or c.get("sin_tapa"):                       # fotos con el envase destapado
        t = bpy.data.objects["tapa"]; t.hide_render = bool(c.get("sin_tapa"))
        if not t.hide_render: x, y = c["tapa_en_mesa_mm"]; t.location = (x*MM, y*MM, -min(v.co.z for v in t.data.vertices))
    luces = [luz(cam, -.25, .2, .12, .12, 1.0), luz(cam, .3, .05, .1, .2, .35), luz(cam, .1, .3, -.2, .15, .8)]
    sc.render.filepath = str(SAL / f"{n}.png")
    bpy.ops.render.render(write_still=True)
    for o in luces: bpy.data.objects.remove(o)
    ren, foto = leer(SAL / f"{n}.png"), leer(ENV / "referencias" / c["foto"])
    al = ren[..., 3:4]
    fondo = np.ones_like(ren) * .93
    gris = ren * al + fondo * (1 - al); gris[..., 3] = 1
    guardar(gris, SAL / f"{n}.png")
    s = al[..., 0] > .5
    borde = np.zeros_like(s)
    for k in (1, 2):
        for ax in (0, 1):
            borde |= s != np.roll(s, k, ax)
    sup = foto.copy(); sup[borde] = (1, .1, .1, 1)
    guardar(np.concatenate([foto, gris, sup], 1), SAL / f"comparacion_{n}.png")
    print("OK", n)
