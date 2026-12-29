"""Pone el archivo de Android de la muestra al lado de cada foto, con la camara de esa foto. Deja renders/fase2/hoja_comparacion.png.
Uso: blender -b --factory-startup --python envases/envase-04/scripts/12_comparar_muestra.py -- --envase envase-04 [--final]
--final: usa la version ligera de la fase 5 y deja la hoja en renders/fase5."""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM
FINAL = "--final" in sys.argv
W, H = 900, 1600; SAL = ENV / "renders" / ("fase5" if FINAL else "fase2"); SAL.mkdir(parents=True, exist_ok=True)
CORTE = {"frente": (80, 1200), "lado_izquierdo": (180, 1300), "atras": (200, 1320), "lado_derecho": (120, 1240), "arriba": (340, 1100), "base": (340, 1100)}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=str(ENV / "export" / "muestra" / ("cintura_transparente.glb" if FINAL else "cintura_muestra.glb")))
for m in bpy.data.materials: m.use_backface_culling = True
r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = W, H; r.film_transparent = False; sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.5, .48, .44, 1)


def leer(p): i = bpy.data.images.load(str(p)); i.colorspace_settings.name = "Non-Color"; a = np.array(i.pixels[:], np.float32).reshape(H, W, 4)[::-1].copy(); bpy.data.images.remove(i); return a


par = {}
for n, c in json.loads((ENV / "camaras.json").read_text(encoding="utf-8")).items():
    cd = bpy.data.cameras.new(n); cam = bpy.data.objects.new(n, cd); sc.collection.objects.link(cam); cd.sensor_fit, cd.sensor_height, cd.clip_start, cd.lens = "VERTICAL", 24, .005, c["focal_px"]/H*24
    d, u, f = (Vector(c[k]) for k in ("derecha", "arriba", "frente")); cam.matrix_world = Matrix.Translation(Vector(c["pos_mm"])*MM) @ Matrix((d, u, -f)).transposed().to_4x4(); sc.camera = cam
    t = SAL / "tmp.png"; r.filepath = str(t); bpy.ops.render.render(write_still=True); y0, y1 = CORTE[n]; par[n] = np.concatenate([leer(ENV / "referencias" / c["foto"])[y0:y1, 150:780], leer(t)[y0:y1, 150:780]], 1); t.unlink()
b = lambda h, w_: np.ones((h, w_, 4), np.float32); F = []
for x, y in (("frente", "lado_izquierdo"), ("atras", "lado_derecho"), ("arriba", "base")): q = np.concatenate([par[x], b(len(par[x]), 24), par[y]], 1); F += [q, b(24, q.shape[1])]
o = np.concatenate(F[:-1]); i = bpy.data.images.new("o", o.shape[1], o.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(o[::-1].ravel()); i.scale(o.shape[1]*2//3, o.shape[0]*2//3)
i.filepath_raw = str(SAL / "hoja_comparacion.png"); i.file_format = "PNG"; i.save(); print("OK hoja")
