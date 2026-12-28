"""Fase 4: renders con materiales. Modos: comparar | catalogo | calibrar
Uso: blender -b blender/envase_trabajo.blend --python scripts/31_render_catalogo.py -- comparar [vista ...]
calibrar ajusta el tinte de materiales.json hasta que el color por altura coincide con las fotos."""
import importlib.util, json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from comun import RAIZ, MM
ARG = sys.argv[sys.argv.index("--") + 1:]
MODO, VISTAS = ARG[0], ARG[1:]
SAL = RAIZ / "renders" / "fase4"; SAL.mkdir(parents=True, exist_ok=True)
CAM = json.loads((AQUI / "camaras.json").read_text(encoding="utf-8"))
sc = bpy.context.scene
APOYO = .2*MM      # aire entre la base y la mesa: sin el, el fondo del vidrio sale negro


def motor(muestras):
    p = bpy.context.preferences.addons["cycles"].preferences
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    for t in ("OPTIX", "CUDA"):
        try: p.compute_device_type = t; p.get_devices()
        except TypeError: continue
        if any(d.type == t for d in p.devices):
            for d in p.devices: d.use = d.type == t
            sc.cycles.device = "GPU"; break
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces, c.glossy_bounces = muestras, True, 32, 32, 12
    c.caustics_refractive = c.caustics_reflective = True
    c.blur_glossy = .5; c.sample_clamp_indirect = 6
    sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"
    sc.render.resolution_percentage = 100


def plano(nombre, color, rug, matriz, tam, vetas=0):
    me = bpy.data.meshes.new(nombre); s = tam/2
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o); o.matrix_world = matriz
    mt = bpy.data.materials.new(nombre); mt.use_nodes = True; nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rug
    if vetas:
        tc, mp, no, mx = (nt.nodes.new("ShaderNode" + t) for t in ("TexCoord", "Mapping", "TexNoise", "Mix"))
        mp.inputs["Scale"].default_value = (30, 500, 1); mp.inputs["Rotation"].default_value = (0, 0, .5); no.inputs["Scale"].default_value = 1; no.inputs["Detail"].default_value = 5
        mx.data_type = "RGBA"; mx.inputs[6].default_value = (*[c*(1 - vetas) for c in color], 1); mx.inputs[7].default_value = (*[c*(1 + vetas) for c in color], 1)
        nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], no.inputs["Vector"])
        nt.links.new(no.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    me.materials.append(mt); return o


def luz(pos, tam, watts, a=(0, 0, .05), forma=None):
    l = bpy.data.lights.new("luz", "AREA"); l.size, l.energy = tam, watts
    if forma: l.shape = "RECTANGLE"; l.size, l.size_y = forma
    o = bpy.data.objects.new("luz", l); sc.collection.objects.link(o); o.location = pos
    o.rotation_euler = (Vector(a) - o.location).to_track_quat("-Z", "Y").to_euler(); return o


def mundo(color, fuerza):
    w = bpy.data.worlds.new("m"); sc.world = w; w.use_nodes = True
    b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*color, 1); b.inputs[1].default_value = fuerza


def camara(n):
    c = CAM[n]; cd = bpy.data.cameras.new(n); cam = bpy.data.objects.new("cam_" + n, cd); sc.collection.objects.link(cam)
    cd.sensor_fit, cd.sensor_height, cd.clip_start, cd.lens = "VERTICAL", 24, .005, c["focal_px"]/1600*24
    r, u, f = (Vector(c[k]) for k in ("derecha", "arriba", "frente"))
    cam.matrix_world = Matrix.Translation(Vector(c["pos_mm"])*MM) @ Matrix((r, u, -f)).transposed().to_4x4()
    sc.camera = cam; return r, u, f, Vector(c["pos_mm"])*MM


def escena_foto(n):
    """Mesa clara, pared al fondo y techo con focos, como en las fotos."""
    r, u, f, pos = camara(n); obs = []
    mundo((1, .98, .94), .16)
    h = Vector((f.x, f.y, 0)); h = h.normalized() if h.length > .5 else Vector((0, 1, 0))
    lado = Vector((h.y, -h.x, 0))
    obs.append(plano("mesa", (.67, .63, .55), .35, Matrix.Translation((0, 0, -APOYO)), 1.6, .10))
    q = Matrix((lado, Vector((0, 0, 1)), -h)).transposed().to_4x4()
    obs.append(plano("pared", (.60, .57, .49), .6, Matrix.Translation(h*.55) @ q, 1.6))
    osc = plano("oscuro", (.02, .02, .025), .5, Matrix.Translation(h*.54 + lado*.35 + Vector((0, 0, .45))) @ q, .35); obs.append(osc)
    # detras de la persona que hace la foto, el local es mas oscuro
    obs.append(plano("atras", (.10, .10, .11), .7, Matrix.Translation(-h*.8) @ q, 1.2))
    for d, l, z, t, w in ((.1, .28, .55, .10, 2.6), (-.25, -.30, .60, .14, 2.6), (-.1, .02, .75, .05, 1.0)):
        obs.append(luz(h*d + lado*l + Vector((0, 0, z)), t, w))
    return obs


def leer(p):
    i = bpy.data.images.load(str(p), check_existing=False); i.colorspace_settings.name = "Non-Color"
    w, h = i.size; a = np.empty(w*h*4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i)
    return a.reshape(h, w, 4)[::-1].copy()


def guardar(a, p):
    i = bpy.data.images.new("x", a.shape[1], a.shape[0]); i.colorspace_settings.name = "Non-Color"
    i.pixels.foreach_set(a[::-1].astype(np.float32).ravel()); i.filepath_raw = str(p); i.file_format = "PNG"; i.save(); bpy.data.images.remove(i)


def lineal(c): return np.where(c <= .04045, c/12.92, ((c + .055)/1.055)**2.4)


def franjas(a, n, zs):
    """Color lineal medio del vidrio a cada altura, en el centro de la cara."""
    c = CAM[n]; pos = np.array(c["pos_mm"]); r, u, f = (np.array(c[k]) for k in ("derecha", "arriba", "frente"))
    k = a.shape[1]/900; out = []
    def px(p): d = np.array(p, float) - pos; z = d @ f; return k*(450 + c["focal_px"]*(d @ r)/z), k*(800 - c["focal_px"]*(d @ u)/z)
    for z in zs:
        y = -17 if n == "frente" else 17
        (x0, y0), (x1, y1) = px((-20, y, z)), px((20, y, z)); x0, x1 = sorted((x0, x1)); yy = (y0 + y1)/2
        out.append(lineal(a[int(yy - 22*k):int(yy + 22*k), int(x0):int(x1), :3]).mean((0, 1)))
    return np.array(out)


def render(p, w, h):
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)


def mats():
    s = importlib.util.spec_from_file_location("mat", AQUI / "30_materiales.py"); x = importlib.util.module_from_spec(s); s.loader.exec_module(x); return x


if MODO == "calibrar":
    motor(48); M = mats(); d = json.loads(M.FICHA.read_text(encoding="utf-8")); tmp = Path(VISTAS[0]); T = np.array(d["vidrio_tinte"])
    foto = {n: leer(RAIZ / "referencias" / CAM[n]["foto"]) for n in ("frente", "atras")}
    zs = np.clip(T[:, 0], 5, 77)
    for paso in range(4):
        M.aplicar(d); ls = []
        for n in foto:
            obs = escena_foto(n); render(tmp / "cal.png", 450, 800)
            for o in obs: bpy.data.objects.remove(o)
            ls.append(np.log(franjas(foto[n], n, zs)/franjas(leer(tmp / "cal.png"), n, zs)))
        e = np.mean(ls, 0); e = e - e[:, 2:]        # solo el matiz (rojo y verde frente a azul); el brillo depende de la luz de la foto
        e[[0, -1]] = 0                              # pie y cuello: tapados por reflejos, se quedan como estan
        print("ERROR paso", paso, "medio", np.abs(e).mean().round(3)); print(e.round(2).tolist())
        if paso == 3: break
        T[:, 1:] = np.minimum.accumulate(np.clip(T[:, 1:]*np.exp(e*.4), .03, .97), 0)   # el azul nunca baja al subir
        d["vidrio_tinte"] = [[round(float(x), 3) for x in f] for f in T]
    txt = json.dumps({**d, "vidrio_tinte": "@"}, indent=1, ensure_ascii=False).replace('"@"', json.dumps(d["vidrio_tinte"]))
    M.FICHA.write_text(txt, encoding="utf-8"); print(d["vidrio_tinte"])
elif MODO == "comparar":
    motor(256)
    for n in VISTAS or list(CAM):
        obs = escena_foto(n); render(SAL / f"{n}.png", 900, 1600)
        for o in obs: bpy.data.objects.remove(o)
        guardar(np.concatenate([leer(RAIZ / "referencias" / CAM[n]["foto"]), leer(SAL / f"{n}.png")], 1), SAL / f"comparacion_{n}.png"); print("OK", n)
else:
    motor(320); mundo((1, 1, 1), .34)
    # fondo infinito: suelo que sube en curva por detras de la camara y del envase segun la vista
    me = bpy.data.meshes.new("fondo"); R0, RC, K = .9, .5, 96
    perf = [(0, 0)] + [(R0 + RC*np.sin(t), RC*(1 - np.cos(t))) for t in np.linspace(0, np.pi/2, 24)] + [(R0 + RC, 1.6)]
    V = [(r*np.cos(2*np.pi*k/K), r*np.sin(2*np.pi*k/K), z - APOYO) for r, z in perf for k in range(K)]
    me.from_pydata(V, [], [(i*K + k, i*K + (k+1) % K, (i+1)*K + (k+1) % K, (i+1)*K + k) for i in range(len(perf)-1) for k in range(K)]); me.shade_smooth()
    o = bpy.data.objects.new("fondo", me); sc.collection.objects.link(o)
    mt = bpy.data.materials.new("fondo"); mt.use_nodes = True; mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.74, .74, .76, 1)
    mt.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .55; me.materials.append(mt)
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = .01
    for n, pos, a, l in (("catalogo_frente", (0, -.62, .10), (0, 0, .054), 150), ("catalogo_tres_cuartos", (.34, -.50, .20), (0, 0, .052), 150),
                         ("catalogo_atras", (-.30, .52, .16), (0, 0, .053), 150), ("catalogo_tapa", (.16, -.26, .22), (0, 0, .088), 150)):
        if VISTAS and n not in VISTAS: continue
        for x in [x for x in bpy.data.objects if x.type == "LIGHT"]: bpy.data.objects.remove(x)
        h = Vector((-pos[0], -pos[1], 0)).normalized(); l_ = Vector((h.y, -h.x, 0)); z = lambda a, b, c: tuple(h*a + l_*b + Vector((0, 0, c)))
        luz(z(-.12, -.36, .20), .1, 1.3, forma=(.10, .45)); luz(z(-.02, .38, .20), .1, .8, forma=(.07, .45)); luz(z(.35, 0, .55), .3, 2.2)
        cam.location = pos; cd.lens = l; cam.rotation_euler = (Vector(a) - cam.location).to_track_quat("-Z", "Y").to_euler()
        render(SAL / f"{n}.png", 1200, 1500); print("OK", n)
