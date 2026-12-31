"""Renders de la fase 4: los cuatro colores con la camara de 05-colores.webp y catalogo por color.
Uso: blender -b envases/envase-08/blender/envase_trabajo.blend --python envases/envase-08/scripts/31_render_colores.py -- --envase envase-08 [--vistas fila,rosa,rojo,lila,amarillo] [--calibrar]
--calibrar mide en el render cuanta luz pasa por cada color y corrige pet y disco en materiales.json hasta igualar la foto."""
import importlib.util, json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM, m
s = importlib.util.spec_from_file_location("materiales", Path(__file__).with_name("30_materiales.py")); Q = importlib.util.module_from_spec(s); s.loader.exec_module(Q)

SAL = ENV / "renders" / "fase4"; SAL.mkdir(parents=True, exist_ok=True); CAL = "--calibrar" in sys.argv; VAR = list(Q.MAT["variantes"]); SOLO = sys.argv[sys.argv.index("--vistas") + 1].split(",") if "--vistas" in sys.argv else ["fila"] + VAR
PARED, MESA = (146, 148, 142), (156, 150, 136)                         # tonos de fondo leidos en la foto
O = Q.todo(); sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; cy = sc.cycles; cy.samples, cy.use_denoising, cy.max_bounces, cy.transmission_bounces = 48 if CAL else 128, True, 20, 20; sc.view_settings.view_transform = "Standard"
pr = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA"):
    try: pr.compute_device_type = t; pr.get_devices()
    except TypeError: continue
    if any(x.type == t for x in pr.devices):
        for x in pr.devices: x.use = x.type == t
        cy.device = "GPU"; break
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; BG = w.node_tree.nodes["Background"]; BG.inputs[0].default_value = (.32, .32, .31, 1)
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit, cd.sensor_height, cd.clip_start = "VERTICAL", 24, .003


def luz(x, y, z, e, a, b): l = bpy.data.lights.new("l", "AREA"); l.shape, l.energy, l.size, l.size_y = "RECTANGLE", e, a, b; q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = (x, y, z); q.rotation_euler = (Vector((0, 0, .09)) - q.location).to_track_quat("-Z", "Y").to_euler(); return q
def plano(n, p, color):
    me = bpy.data.meshes.new(n); me.from_pydata([[x*MM for x in q] for q in p], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); mt = bpy.data.materials.new(n); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); e, u = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial"); e.inputs[0].default_value = (*Q.lin(color), 1); nt.links.new(e.outputs[0], u.inputs[0]); me.materials.append(mt); return o
def leer(p): i = bpy.data.images.load(str(p), check_existing=False); i.colorspace_settings.name = "Non-Color"; W, H = i.size; a = np.array(i.pixels[:], np.float32).reshape(H, W, 4)[::-1].copy(); bpy.data.images.remove(i); return a
def guardar(a, p): i = bpy.data.images.new("o", a.shape[1], a.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(a[::-1].astype(np.float32).ravel()); i.filepath_raw = str(p); i.file_format = "PNG"; i.save(); bpy.data.images.remove(i)
def sacar(p, W, H, esc=100): r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, esc; r.filepath = str(p); bpy.ops.render.render(write_still=True)


C = json.loads((ENV / "camara_colores.json").read_text(encoding="utf-8")); PX = C["px"]
if "fila" in SOLO or CAL:
    cd.lens = C["focal_px"]/PX[1]*24; d, u, f = (np.array(C[k]) for k in ("derecha", "arriba", "frente")); cam.matrix_world = Matrix.Translation(Vector(C["pos_mm"])*MM) @ Matrix((d, u, -f)).transposed().to_4x4()
    extra = [plano("mesa", [(-1500, -500, -.2), (1500, -500, -.2), (1500, 300, -.2), (-1500, 300, -.2)], MESA), plano("pared", [(-1500, 300, -.2), (1500, 300, -.2), (1500, 300, 1500), (-1500, 300, 1500)], PARED), luz(-.1, -.5, .7, 1.2, .02, .6), luz(.12, -.5, .7, 1.2, .02, .6)]
    for k in VAR:
        for n, o in O.items():
            c = o.copy(); c.data = o.data.copy(); sc.collection.objects.link(c); extra.append(c); c.location = (C["sitios_mm"][k][0]*MM, C["sitios_mm"][k][1]*MM, 0)
            if n == "cuerpo": Q.poner(c, k)
    for o in O.values(): o.hide_render = True
    px = lambda p: (lambda q: (int(PX[0]/2 + C["focal_px"]*q[0]/q[2]), int(PX[1]/2 - C["focal_px"]*q[1]/q[2])))([(np.array(p) - C["pos_mm"]) @ e for e in (d, u, f)])
    lineal = lambda c: np.where(c <= .04045, c/12.92, ((c + .055)/1.055)**2.4); t = SAL / "tmp.png"
    for vuelta in range(4 if CAL else 1):
        sacar(t, *PX, 50 if CAL else 100); a = leer(t); e = a.shape[0]/PX[1]; med = lambda p, q=4: np.median(lineal(a[int(p[1]*e) - q:int(p[1]*e) + q, int(p[0]*e) - q:int(p[0]*e) + q, :3]), (0, 1)); peor = 0
        for k in VAR:
            x, y = C["sitios_mm"][k]; v = Q.MAT["variantes"][k]; pared = (med(px((x - 14, y, 55))) + med(px((x + 16, y, 55))))/2/np.array(Q.lin(MESA if px((0, 0, 55))[1] > px((0, 300, 0))[1] else PARED)); disco = med(px((x - 6, y - 4, 4)), 2)/np.array(Q.lin(MESA)); print("PASO", k, pared.round(3).tolist(), "foto", v["paso"], "| disco", disco.round(3).tolist(), "foto", v["paso_disco"])
            if CAL:
                for campo, hay, meta, exp in (("pet", pared, v["paso"], .25), ("disco", disco, v["paso_disco"], .4)): v[campo] = [round(float(np.clip(c*(q/max(h, 1e-4))**exp, .02, 1)), 3) for c, h, q in zip(v[campo], hay, meta)]
                Q.pet("pet_" + k, v["pet"]); Q.pet("disco_" + k, v["disco"])
    if CAL: j = json.dumps(Q.MAT, ensure_ascii=False, indent=1); import re; (ENV / "materiales.json").write_text(re.sub(r"\[\s+([^\[\]{}]*?)\s+\]", lambda q: "[" + re.sub(r"\s+", " ", q[1]) + "]", j) + "\n", encoding="utf-8"); print("OK calibrado"); sys.exit()
    foto = leer(ENV / "referencias" / C["foto"]); guardar(np.concatenate([foto[540:1420, 170:1350], a[540:1420, 170:1350]], 0), SAL / "comparacion_fila.png"); t.unlink(); print("OK fila")
    for o in extra: bpy.data.objects.remove(o)
    for o in O.values(): o.hide_render = False
BG.inputs[0].default_value = (.62, .62, .61, 1); T = m("alto_total_con_tapa")
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -.0002)); bpy.context.object.data.materials.append(Q.liso("mesa_clara", (.62, .61, .59), .6)); luz(-.45, -.35, .5, 2, .1, .5); luz(.5, -.2, .4, .8, .1, .5)
for k in [x for x in VAR if x in SOLO]:
    Q.poner(O["cuerpo"], k)
    for n, tapa in (("con_tapa", True), ("sin_tapa", False)):
        O["tapa"].hide_render = not tapa; cam.location = (.16, -.52, .2); cam.rotation_euler = (Vector((0, 0, T/2 - .004)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cd.lens = 58; sacar(SAL / f"{k}_{n}.png", 700, 1100); print("OK", k, n)
