"""Fase 5 del Ibiza: vuelve a abrir los 16 archivos finales, comprueba piezas, medidas y materiales, y fotografia los USDZ con la camara de 05-colores.webp.
Uso: blender -b --factory-startup --python envases/envase-08/scripts/43_revisar.py -- --envase envase-08"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
from pxr import Usd, UsdGeom, UsdShade
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM, crudo

MOD, SAL = ENV / "export" / "muestra", ENV / "renders" / "fase5"; SAL.mkdir(parents=True, exist_ok=True); VAR = json.loads((ENV / "materiales.json").read_text(encoding="utf-8"))["variantes"]; C = json.loads((ENV / "camara_colores.json").read_text(encoding="utf-8")); W, H = C["px"]; mal = 0
lin = lambda c: tuple((x/255/12.92 if x/255 <= .04045 else ((x/255 + .055)/1.055)**2.4) for x in c) + (1,)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; quedan = {"": [], "_sin-tapa": []}
for c in VAR:
    for s in quedan:
        alto, ancho = (crudo("alto_total_con_tapa"), crudo("tapa_ancho_inferior")) if not s else (crudo("alto_hombro") + crudo("valvula_alto"), crudo("cuerpo_diametro")); piezas = ["cuerpo", *(["tapa"] if not s else []), "tubo", "valvula"]
        for ext in ("glb", "usdz"):
            f = MOD / f"ibiza_{c}{s}.{ext}"; antes = set(bpy.data.objects); (bpy.ops.import_scene.gltf if ext == "glb" else bpy.ops.wm.usd_import)(filepath=str(f)); nu = [o for o in bpy.data.objects if o not in antes]; bpy.context.view_layer.update()
            P = np.array([o.matrix_world @ v.co for o in nu if o.type == "MESH" for v in o.data.vertices])/MM; med = P.max(0) - P.min(0); ok = np.allclose(med, (ancho, ancho, alto), atol=.15) and abs(P.min(0)[2]) < .05
            if ext == "usdz":
                e = Usd.Stage.Open(str(f)); m = [p for p in e.Traverse() if p.IsA(UsdGeom.Mesh)]; hay = sorted(p.GetName() for p in m); claros = [p.GetName() for p in m if UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0].ComputeSurfaceSource("")[0].GetInput("opacity").HasConnectedSource()]; ok &= hay == piezas and claros == ["cuerpo"]; quedan[s].append((c, nu))
            else: hay = sorted(o.name.split(".")[0] for o in nu if o.type == "MESH"); ok &= hay == piezas
            mal += not ok; print("ARCHIVO", "OK" if ok else "FALLO", f.name, med.round(1).tolist(), hay)
            if ext == "glb":
                for o in nu: bpy.data.objects.remove(o)
for m in bpy.data.materials: m.use_backface_culling = True


def plano(n, p, color):
    me = bpy.data.meshes.new(n); me.from_pydata([[x*MM for x in q] for q in p], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e, u = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial"); e.inputs[0].default_value = lin(color); nt.links.new(e.outputs[0], u.inputs[0]); me.materials.append(m)


plano("mesa", [(-1500, -500, -.2), (1500, -500, -.2), (1500, 300, -.2), (-1500, 300, -.2)], (156, 150, 136)); plano("pared", [(-1500, 300, -.2), (1500, 300, -.2), (1500, 300, 1500), (-1500, 300, 1500)], (146, 148, 142))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.45, .44, .43, 1)
for x, e in ((-.45, 2.5), (.5, 1.2)): l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = .25, e; q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = (x, -.6, .5); q.rotation_euler = (Vector((0, 0, .09)) - q.location).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit, cd.sensor_height, cd.clip_start, cd.lens = "VERTICAL", 24, .003, C["focal_px"]/H*24
d, u, f = (Vector(C[k]) for k in ("derecha", "arriba", "frente")); cam.matrix_world = Matrix.Translation(Vector(C["pos_mm"])*MM) @ Matrix((d, u, -f)).transposed().to_4x4()
r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = W, H; sc.view_settings.view_transform = "Standard"
def leer(p): i = bpy.data.images.load(str(p), check_existing=False); i.colorspace_settings.name = "Non-Color"; a = np.array(i.pixels[:], np.float32).reshape(H, W, 4)[::-1].copy(); bpy.data.images.remove(i); return a[540:1420, 170:1350]
F = [leer(ENV / "referencias" / C["foto"])]; t = SAL / "tmp.png"
for s, g in quedan.items():
    for q, l in quedan.items():
        for c, nu in l:
            for o in nu: o.hide_render = q != s
    for c, nu in g:
        for o in nu:
            if o.parent is None: o.location += Vector((*C["sitios_mm"][c], 0))*MM
    r.filepath = str(t); bpy.ops.render.render(write_still=True); F.append(leer(t)); t.unlink()
o = np.concatenate(F, 0); i = bpy.data.images.new("o", o.shape[1], o.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(o[::-1].ravel()); i.filepath_raw = str(SAL / "iphone_usdz.png"); i.file_format = "PNG"; i.save(); print("REVISION", "FALLO" if mal else "OK")
