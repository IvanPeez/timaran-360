"""Renders de la fase 3 en Cycles: junto a cada foto con su camara, y detalles de valvula, base y tapa. El PET lleva un tono provisional.
Uso: blender -b envases/envase-08/blender/envase_trabajo.blend --python envases/envase-08/scripts/21_render_detalle.py -- --envase envase-08 [--vistas frente,base]"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM, m

SAL = ENV / "renders" / "fase3"; SAL.mkdir(parents=True, exist_ok=True); SOLO = sys.argv[sys.argv.index("--vistas") + 1].split(",") if "--vistas" in sys.argv else None
sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.transmission_bounces = 96, True, 16, 16; sc.view_settings.view_transform = "Standard"
pr = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA"):
    try: pr.compute_device_type = t; pr.get_devices()
    except TypeError: continue
    if any(x.type == t for x in pr.devices):
        for x in pr.devices: x.use = x.type == t
        sc.cycles.device = "GPU"; break
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.3, .3, .295, 1)
O = {n: bpy.data.objects[n] for n in ("cuerpo", "valvula", "tubo", "tapa")}


def mat(n, color, rug, trans=0):
    x = bpy.data.materials.new(n); x.use_nodes = True; b = x.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rug; b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = 1.5; return x


for n, x in (("cuerpo", mat("pet", (.86, .80, .94), .02, 1)), ("valvula", mat("blanco", (.78, .77, .74), .25)), ("tubo", mat("tubo", (.80, .78, .86), .4)), ("tapa", mat("tapa", (.80, .80, .79), .5))): O[n].data.materials.clear(); O[n].data.materials.append(x)
bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, 0, -.0002)); mesa = bpy.context.object; mesa.data.materials.append(mat("mesa", (.55, .53, .47), .6))
for x, y, z, e, s in ((-.45, -.2, .4, 2.2, .2), (.4, -.3, .3, .3, .3), (.1, .5, .5, 1, .4)):
    l = bpy.data.lights.new("l", "AREA"); l.energy, l.size = e, s; q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = (x, y, z); q.rotation_euler = (Vector((0, 0, .09)) - q.location).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit, cd.sensor_height, cd.clip_start = "VERTICAL", 24, .003


def leer(p, W, H): i = bpy.data.images.load(str(p), check_existing=False); i.colorspace_settings.name = "Non-Color"; a = np.array(i.pixels[:], np.float32).reshape(H, W, 4)[::-1].copy(); bpy.data.images.remove(i); return a
def guardar(a, p): i = bpy.data.images.new("o", a.shape[1], a.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(a[::-1].ravel()); i.filepath_raw = str(p); i.file_format = "PNG"; i.save(); bpy.data.images.remove(i)
def sacar(n, W, H, esc=100): r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, esc; r.filepath = str(SAL / f"{n}.png"); bpy.ops.render.render(write_still=True); print("OK", n)


for n, c in json.loads((ENV / "camaras.json").read_text(encoding="utf-8")).items():
    if SOLO and n not in SOLO: continue
    cd.lens = c["focal_px"]/1600*24; d, u, f = (Vector(c[k]) for k in ("derecha", "arriba", "frente")); cam.matrix_world = Matrix.Translation(Vector(c["pos_mm"])*MM) @ Matrix((d, u, -f)).transposed().to_4x4()
    O["tapa"].hide_render = "tapa_en_mesa_mm" not in c; O["tapa"].location = (0, 0, 0)
    if not O["tapa"].hide_render: x, y = c["tapa_en_mesa_mm"]; O["tapa"].location = (x*MM, y*MM, -(m("alto_total_con_tapa") - m("tapa_alto")))
    sacar(n, 900, 1600); a = leer(SAL / f"{n}.png", 900, 1600); guardar(np.concatenate([leer(ENV / "referencias" / c["foto"], 900, 1600), a], 1), SAL / f"comparacion_{n}.png")
O["tapa"].location = (0, 0, 0)
H, T = m("alto_hombro"), m("alto_total_con_tapa")
for n, desde, mira, lente, tapa in (("tapada", (.14, -.42, .2), (0, 0, T/2), 42, True), ("detalle_valvula", (.05, -.17, H + .055), (0, 0, H + .018), 60, False), ("detalle_base", (.03, -.13, .095), (0, 0, .008), 52, False), ("debajo", (.03, -.10, -.14), (0, 0, .03), 50, False), ("tapa_interior", (.03, -.08, -.13), (0, 0, T - .05), 60, None)):
    if SOLO and n not in SOLO: continue
    O["tapa"].hide_render = tapa is False; mesa.hide_render = n in ("debajo", "tapa_interior")
    for k in ("cuerpo", "valvula", "tubo"): O[k].hide_render = tapa is None
    cam.location = desde; cam.rotation_euler = (Vector(mira) - cam.location).to_track_quat("-Z", "Y").to_euler(); cd.lens = lente; sacar(n, 900, 1100)
