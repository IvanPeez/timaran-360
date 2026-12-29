"""Fase 4 de Rassas: comparar (misma camara que cada foto, foto a la izquierda) o catalogo (fondo de estudio).
Uso: blender -b envases/envase-02/blender/envase_trabajo.blend --python envases/envase-02/scripts/31_render_catalogo.py -- --envase envase-02 comparar frente
Con --color dorado (rojo, negro) cambia el color; sin el, transparente."""
import importlib.util, json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM, crudo
A = sys.argv[sys.argv.index("--") + 1:]; i = A.index("--envase"); del A[i:i+2]; COLOR = "transparente"
if "--color" in A: i = A.index("--color"); COLOR = A[i+1]; del A[i:i+2]
MODO, VISTAS = A[0], A[1:]; PRE = "" if COLOR == "transparente" else COLOR + "_"
SAL = ENV / "renders" / "fase4"; SAL.mkdir(parents=True, exist_ok=True); sc = bpy.context.scene; APOYO = .2*MM
CAM = json.loads((ENV / "camaras.json").read_text(encoding="utf-8"))


def motor(n):
    p = bpy.context.preferences.addons["cycles"].preferences; sc.render.engine = "CYCLES"; c = sc.cycles
    for t in ("OPTIX", "CUDA"):
        try: p.compute_device_type = t; p.get_devices()
        except TypeError: continue
        if any(d.type == t for d in p.devices):
            for d in p.devices: d.use = d.type == t
            c.device = "GPU"; break
    c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces, c.glossy_bounces = n, True, 32, 32, 12
    c.caustics_refractive = c.caustics_reflective = True; c.blur_glossy = .3; c.sample_clamp_indirect = 6
    sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"; sc.render.resolution_percentage = 100


def plano(n, color, rug, m, tam, alto=None, emite=0, vetas=0):
    me = bpy.data.meshes.new(n); s, t = tam/2, (alto or tam)/2; me.from_pydata([(-s, -t, 0), (s, -t, 0), (s, t, 0), (-s, t, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); o.matrix_world = m; mt = bpy.data.materials.new(n); mt.use_nodes = True; nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rug
    if emite: b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = emite
    if vetas:
        tc, mp, no, mx = (nt.nodes.new("ShaderNode" + t) for t in ("TexCoord", "Mapping", "TexNoise", "Mix")); mp.inputs["Scale"].default_value = (30, 500, 1); no.inputs["Scale"].default_value = 1; no.inputs["Detail"].default_value = 5
        mx.data_type = "RGBA"; mx.inputs[6].default_value = (*[c*(1 - vetas) for c in color], 1); mx.inputs[7].default_value = (*[c*(1 + vetas) for c in color], 1)
        for x, y in ((tc.outputs["Object"], mp.inputs[0]), (mp.outputs[0], no.inputs["Vector"]), (no.outputs[0], mx.inputs[0]), (mx.outputs[2], b.inputs["Base Color"])): nt.links.new(x, y)
    me.materials.append(mt); return o


def luz(q, watts, tam=None, forma=None, a=(0, 0, .06)):
    l = bpy.data.lights.new("luz", "AREA"); l.energy = watts
    if forma: l.shape = "RECTANGLE"; l.size, l.size_y = forma
    else: l.size = tam
    o = bpy.data.objects.new("luz", l); sc.collection.objects.link(o); o.location = q; o.rotation_euler = (Vector(a) - o.location).to_track_quat("-Z", "Y").to_euler()


def mundo(c, f): w = bpy.data.worlds.new("m"); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*c, 1); b.inputs[1].default_value = f


def leer(p):
    i = bpy.data.images.load(str(p), check_existing=False); i.colorspace_settings.name = "Non-Color"; w, h = i.size; a = np.empty(w*h*4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h, w, 4)


def render(p, w, h): sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)


def foto(n):
    c = CAM[n]; cd = bpy.data.cameras.new(n); cam = bpy.data.objects.new(n, cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.sensor_fit, cd.sensor_height, cd.clip_start, cd.lens = "VERTICAL", 24, .005, c["focal_px"]/1600*24
    r, u, f = (Vector(c[k]) for k in ("derecha", "arriba", "frente")); cam.matrix_world = Matrix.Translation(Vector(c["pos_mm"])*MM) @ Matrix((r, u, -f)).transposed().to_4x4()
    mundo((1, .98, .95), .22); s = -1 if n == "base" else 1; z0 = crudo("alto_total_con_tapa")*MM + APOYO if s < 0 else -APOYO; Z = Vector((0, 0, s))
    h = Vector((f.x, f.y, 0)); h = h.normalized() if h.length > .5 else Vector((0, 1, 0)); l = h.cross(Z); m = lambda p, x, y: Matrix.Translation(p) @ Matrix((x, y, x.cross(y))).transposed().to_4x4(); base = Vector((0, 0, z0))
    plano("mesa", (.60, .57, .51), .38, m(base, l, h), 1.6, vetas=.09)
    plano("pared", (.56, .54, .48), .6, m(base + h*.6 + Z*.8, l, Z), 2.4, 1.6)
    plano("atras", (.05, .05, .055), .7, m(base - h*.8 + Z*.8, -l, Z), 2.4, 1.6)          # quien toma la foto tapa la luz
    for x, w, k in ((-.5, .10, 1.6), (.42, .07, 1.3), (.75, .25, .5)): plano("ventana", (.9, .93, 1), .5, m(base - h*.25 + l*x + Z*.35, (Vector((0, 0, 0)) - l*x + h*.25).normalized().cross(Z)*-1, Z), w, .7, emite=k)
    for a, b, c_, t, w in ((.1, .28, .55, .08, 1.8), (-.25, -.30, .60, .12, 1.8), (-.1, .02, .75, .05, .9)): luz(base + h*a + l*b + Z*c_, w, t, a=base + Z*.06)
    render(SAL / f"tmp_{n}.png", 900, 1600); a = np.concatenate([leer(ENV / "referencias" / c["foto"]), leer(SAL / f"tmp_{n}.png")], 1); (SAL / f"tmp_{n}.png").unlink()
    i = bpy.data.images.new("x", a.shape[1], a.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(a.ravel()); i.filepath_raw = str(SAL / f"comparacion_{n}.png"); i.file_format = "PNG"; i.save(); print("OK", n)


CATALOGO = {"catalogo_frente": ((0, -.72, .10), (0, 0, .066), 150), "catalogo_tres_cuartos": ((.38, -.58, .20), (0, 0, .064), 150),
            "catalogo_lado": ((.70, -.12, .12), (0, 0, .066), 150), "catalogo_tapa": ((.27, -.17, .21), (0, 0, .117), 170)}


def catalogo(n):
    q, a, lente = CATALOGO[n]; claro = COLOR != "transparente"; mundo((1, 1, 1), 1.1 if claro else .38); K, R0, RC = 96, 1., .5
    P = [(0, 0)] + [(R0 + RC*np.sin(t), RC*(1 - np.cos(t))) for t in np.linspace(0, np.pi/2, 24)] + [(R0 + RC, 1.6)]; me = bpy.data.meshes.new("fondo")
    me.from_pydata([(r*np.cos(2*np.pi*k/K), r*np.sin(2*np.pi*k/K), z - APOYO) for r, z in P for k in range(K)], [], [(i*K + k, i*K + (k+1) % K, (i+1)*K + (k+1) % K, (i+1)*K + k) for i in range(len(P)-1) for k in range(K)]); me.shade_smooth()
    sc.collection.objects.link(bpy.data.objects.new("fondo", me)); mt = bpy.data.materials.new("fondo"); mt.use_nodes = True; b = mt.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.88, .88, .88, 1) if claro else (.74, .74, .75, 1); b.inputs["Roughness"].default_value = .55; me.materials.append(mt)
    h = Vector((-q[0], -q[1], 0)).normalized(); l = Vector((h.y, -h.x, 0)); z = lambda a, b, c: h*a + l*b + Vector((0, 0, c))
    luz(z(.12, -.42, .20), 1.8, forma=(.07, .45)); luz(z(-.02, .38, .20), 1., forma=(.06, .45)); luz(z(.35, 0, .58), 2.4, .3)
    if claro:                                                # estudio blanco: detras de la camara, lo que se refleja
        m = Matrix((l, Vector((0, 0, 1)), l.cross(Vector((0, 0, 1))))).transposed().to_4x4()
        plano("piso_oscuro", (.02,)*3, .9, Matrix.Translation(z(-.60, 0, .001)) @ Matrix((l, h, l.cross(h))).transposed().to_4x4(), 1.2, .70).visible_camera = False   # solo se ve reflejado
        # detras de la camara, un fondo que pasa de claro a oscuro en diagonal: es lo que se refleja en la cara
        o = plano("reflejo", (1, 1, 1), .9, Matrix.Translation(z(-.95, 0, .30)) @ m, .90, .60, emite=1); nt = o.data.materials[0].node_tree; N, L = nt.nodes.new, nt.links.new
        tc, dt, ra = N("ShaderNodeTexCoord"), N("ShaderNodeVectorMath"), N("ShaderNodeValToRGB"); dt.operation = "DOT_PRODUCT"; dt.inputs[1].default_value = (.55, .65, 0); b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        e = ra.color_ramp.elements; ra.color_ramp.interpolation = "EASE"; e[0].position, e[0].color = .33, (.85, .85, .85, 1); e[1].position, e[1].color = .43, (.03, .03, .034, 1)
        L(tc.outputs["Generated"], dt.inputs[0]); L(dt.outputs["Value"], ra.inputs[0]); L(ra.outputs[0], b.inputs["Emission Color"])
    # banderas negras a los lados, como en la foto de producto: dibujan los filos del vidrio claro
    for s in (-1, 1): plano("bandera", (.004,)*3, .9, Matrix.Translation(z(.10, s*.20, .12)) @ Matrix((h, Vector((0, 0, 1)), h.cross(Vector((0, 0, 1))))).transposed().to_4x4(), .16, .30).visible_camera = False
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start, cd.lens = .01, lente; cam.location = q
    cam.rotation_euler = (Vector(a) - cam.location).to_track_quat("-Z", "Y").to_euler(); render(SAL / f"{PRE}{n}.png", 1200, 1500); print("OK", n)


_e = importlib.util.spec_from_file_location("mat", Path(__file__).resolve().parent / "30_materiales.py"); _m = importlib.util.module_from_spec(_e); _e.loader.exec_module(_m); _m.aplicar(COLOR)
motor(160)
for n in VISTAS: (foto if MODO == "comparar" else catalogo)(n)
