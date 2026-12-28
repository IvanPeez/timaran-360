"""Fase 5a: fotografia el vidrio real (refraccion de Cycles) columna a columna y lo guarda para pintarlo en la textura.
Uso: blender -b blender/envase_trabajo.blend --python scripts/40_hornear.py -- azul   (o rosa, cristal, humo; despues de 30_materiales.py)
Deja export/final/horneado/<nombre>.npz: imagenes en luz lineal y su encuadre en mm."""
import importlib.util, json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from comun import RAIZ, MM
import atlas as at

SAL = RAIZ / "export" / "final" / "horneado"; SAL.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
NOMBRE = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "azul"
_e = importlib.util.spec_from_file_location("mat", AQUI / "30_materiales.py"); mat = importlib.util.module_from_spec(_e); _e.loader.exec_module(mat)
F = json.loads(mat.FICHA.read_text(encoding="utf-8"))
_v = next(v for k, v in F["variantes"].items() if v.get("horneado", k) == NOMBRE)
if _v.get("tinte"): F["vidrio_tinte"] = _v["tinte"]
mat.aplicar(F)
for o in list(bpy.data.objects):
    if o.name != "vidrio": bpy.data.objects.remove(o)       # tapa, valvula y tubo son piezas reales, no se pintan
p = bpy.context.preferences.addons["cycles"].preferences
sc.render.engine = "CYCLES"
for t in ("OPTIX", "CUDA"):
    try: p.compute_device_type = t; p.get_devices()
    except TypeError: continue
    if any(d.type == t for d in p.devices):
        for d in p.devices: d.use = d.type == t
        sc.cycles.device = "GPU"; break
c = sc.cycles
c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces, c.glossy_bounces = 128, True, 32, 32, 12
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "RGB"
# entorno: mesa clara abajo, sala mas oscura arriba y dos focos que dan los destellos
w = bpy.data.worlds.new("horno"); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes.new, nt.links.new
tc, sep, mr, ramp = (N("ShaderNode" + x) for x in ("TexCoord", "SeparateXYZ", "MapRange", "ValToRGB"))
mr.inputs[1].default_value, mr.inputs[2].default_value = -1, 1
L(tc.outputs["Generated"], sep.inputs[0]); L(sep.outputs["Z"], mr.inputs[0]); L(mr.outputs[0], ramp.inputs[0])
e = ramp.color_ramp.elements; B_ = at.BLANCO
e[0].position, e[0].color = .50, (B_, B_, B_, 1); e[1].position, e[1].color = .80, (.42, .42, .46, 1)
L(ramp.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = 1
for v in range(4):                                           # cuatro focos iguales alrededor, para que ninguna cara quede apagada
    a = np.pi/4 + v*np.pi/2
    l = bpy.data.lights.new("foco", "AREA"); l.size, l.energy = .07, 1.6
    o = bpy.data.objects.new("foco", l); sc.collection.objects.link(o); o.location = (.35*np.cos(a), .35*np.sin(a), .38)
    o.rotation_euler = (Vector((0, 0, .05)) - o.location).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = "ORTHO"; cd.clip_start = .001
out = {}
for nombre, v in at.vistas().items():
    r, u, f = v["r"], v["u"], v["f"]
    x0, x1, y0, y1 = v["caja"]
    W, H = v["px"]
    esc = max(W/((x1 - x0)/MM), H/((y1 - y0)/MM))            # pixeles por mm, luego se ajusta al hueco
    rw, rh = int(np.ceil((x1 - x0)/MM*esc)), int(np.ceil((y1 - y0)/MM*esc))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rw, rh, 100
    cd.sensor_fit = "VERTICAL"; cd.ortho_scale = y1 - y0
    pos = r*(x0 + x1)/2 + u*(y0 + y1)/2 - f*.25
    cam.matrix_world = Matrix.Translation(Vector(pos)) @ Matrix((Vector(r), Vector(u), Vector(-f))).transposed().to_4x4()
    sc.render.filepath = str(SAL / f"tmp_{NOMBRE}.exr"); bpy.ops.render.render(write_still=True)
    i = bpy.data.images.load(sc.render.filepath, check_existing=False)
    a = np.empty(rw*rh*4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i)
    a = a.reshape(rh, rw, 4)[..., :3]
    out[nombre] = at.ajustar(a, W, H)
(SAL / f"tmp_{NOMBRE}.exr").unlink()
np.savez_compressed(SAL / f"{NOMBRE}.npz", **out)
print("OK horneado", NOMBRE, len(out), {k: round(float(v.mean()), 2) for k, v in out.items()})
