"""Fase 4 de un envase redondo: colores de materiales.json. Guarda envase_trabajo.blend con todos los materiales y saca los renders.
Uso: blender -b envases/envase-05/blender/envase_trabajo.blend --python envases/comun/redondo_30_colores.py -- --envase envase-05 --vistas guardar,fila,dorado,azul
Los colores con "cuerpo" van pintados y opacos: salen en renders/fase4_pintados, con "fila_pintados" y las hojas "foto_*" (render junto a su foto, segun fotos_pintados)."""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ENV, MM, crudo
import redondo as R, redondo_vidrio as V

SAL = ENV / "renders" / "fase4"; SAL.mkdir(parents=True, exist_ok=True); FICHA = json.loads((ENV / "materiales.json").read_text(encoding="utf-8")); VAR = FICHA["variantes"]
PIN = [n for n, x in VAR.items() if "cuerpo" in x]; LISOS = [n for n in VAR if n not in PIN]; SAL2 = ENV / "renders" / "fase4_pintados"; FOTOS = FICHA.get("fotos_pintados", {})
QUE = sys.argv[sys.argv.index("--vistas") + 1].split(",") if "--vistas" in sys.argv else ["guardar", "fila", *VAR, *(["fila_pintados", *FOTOS] if PIN else [])]; H = crudo("alto_total_con_tapa")*MM; PASO = crudo("tapa_diametro")*1.32*MM
sc = bpy.context.scene; O = bpy.data.objects


def material(n, color, rug, metal=0, trans=0):
    if n in bpy.data.materials: bpy.data.materials.remove(bpy.data.materials[n])
    mt = bpy.data.materials.new(n); mt.use_nodes = True; mt.use_fake_user = True; b = mt.node_tree.nodes["Principled BSDF"]
    for k, v in (("Base Color", (*color, 1)), ("Roughness", rug), ("Metallic", metal), ("Transmission Weight", trans)): b.inputs[k].default_value = v
    return mt


def poner(o, m): o.data.materials.clear(); o.data.materials.append(m)


if PIN:                                                                # cuerpo pintado: solo la cara de afuera, con su propio canto de base
    d = R.numeros(); d["base_radio"] = d.get("base_radio_pintado", d["base_radio"]); d["alto_vidrio"] -= .05
    if "cuerpo" in O: O.remove(O["cuerpo"])
    R.objeto("cuerpo", R.si.vidrio(d, 12), .5).hide_render = True
    if hasattr(R.si, "valvula"):                                       # anillo de la valvula, a la vista entre el cuerpo y la tapa
        if "anillo" in O: O.remove(O["anillo"])
        R.objeto("anillo", R.si.valvula(d), .5, 64, False).hide_render = True
T = {n: material("tapa_" + n, c, r, m) for n, x in VAR.items() for c, m, r in (x["tapa"],)}
C = {n: material("cuerpo_" + n, c, r, m) for n in PIN for c, m, r in (VAR[n]["cuerpo"],)}; cristal = V.cristal(); cristal.use_fake_user = True
poner(O["vidrio"], cristal); poner(O["tapa"], T[FICHA["inicial"]])
for n in ("valvula", "tubo"): c, r, t = FICHA[n]; poner(O[n], material(n + "_plastico", c, r, 0, t))
if "anillo" in O: c, m, r = FICHA["anillo"]; poner(O["anillo"], material("anillo_metal", c, r, m))
if "guardar" in QUE: bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend")); print("OK guardar")

# cuarto: mesa clara, panel detras, techo con lamparas en marco y franjas oscuras del lado de quien mira
V.gpu(); sc.view_settings.view_transform = "Standard"; c = sc.cycles; c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces, c.sample_clamp_indirect = 128, True, 24, 24, 4


def caja(n, p, t, color=None, luz=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p); o = bpy.context.object; o.scale = t; m = bpy.data.materials.get("cuarto_" + n) or material("cuarto_" + n, color or (1, 1, 1), .6)
    if luz: b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value = (1, .98, .95, 1); b.inputs["Emission Strength"].default_value = luz
    o.data.materials.append(m); return o


caja("mesa", (0, .16, -.0101), (3, .66, .02), (.66, .63, .58)); caja("panel", (0, .5, .5), (3, .02, 1.4), (.50, .48, .43)); caja("techo", (0, -.6, 1.9), (6, 5, .02), (.42, .42, .41))
g0 = -115                                                              # franjas en arco alrededor de la mesa: grados y gris de cada una
for k, (t, g) in enumerate(((30, .30), (9, .05), (22, .42), (6, .10), (15, .03), (24, .24), (5, .62), (19, .05), (12, .34), (27, .12), (8, .70), (21, .04), (17, .38), (15, .15))):
    r = np.radians(g0 + t/2); o = caja(f"franja{k}", (1.3*np.sin(r), -1.3*np.cos(r), .15), (2*1.3*np.tan(np.radians(t/2)), .03, 2.4), (g, g*.97, g*.93)); o.rotation_euler.z = r; g0 += t
for k, (x, y, a, b) in enumerate(((.12, -.50, .80, .46), (.66, -.16, .30, .30))):
    for q, t in (((x, y - b/2), (a, .016)), ((x, y + b/2), (a, .016)), ((x - a/2, y), (.016, b)), ((x + a/2, y), (.016, b))): caja(f"marco{k}", (*q, 1.05), (*t, .012), None, 26)
w = bpy.data.worlds.new("cuarto"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30, .30, .30, 1); sc.view_settings.exposure = 0
l = bpy.data.lights.new("relleno", "AREA"); l.size, l.energy = .8, 14; q = O.new("relleno", l); sc.collection.objects.link(q); q.location = (-.3, -.5, 1.3); q.rotation_euler = (Vector((0, 0, .05)) - q.location).to_track_quat("-Z", "Y").to_euler(); q.visible_glossy = q.visible_transmission = False
cd = bpy.data.cameras.new("c"); cam = O.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = .005


def render(n, pos, a, lente, res, SAL=SAL):
    SAL.mkdir(parents=True, exist_ok=True)
    cam.location = pos; cam.rotation_euler = (Vector(a) - cam.location).to_track_quat("-Z", "Y").to_euler(); cd.lens = lente; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = str(SAL / f"{n}.png"); bpy.ops.render.render(write_still=True); print("OK", n)


def vestir(n):
    O["vidrio"].hide_render = O["valvula"].hide_render = O["tubo"].hide_render = n in C                        # el cuerpo pintado no deja ver el interior
    if PIN: O["cuerpo"].hide_render = n not in C
    if "anillo" in O: O["anillo"].hide_render = n not in C
    if n in C: poner(O["cuerpo"], C[n])


def fila(nombre, ns, paso, *camara, carpeta=SAL):
    out = []; base = [O[n] for n in ("vidrio", "tapa", "valvula", "tubo", *(k for k in ("cuerpo", "anillo") if k in O))]; pintado = [o for o in base if o.name in ("cuerpo", "tapa", "anillo")]
    for k, n in enumerate(ns):
        for o in (pintado if n in C else base[:4]):
            p = o.copy(); p.hide_render = False; sc.collection.objects.link(p); out.append(p); p.location.x = (k - (len(ns) - 1)/2)*paso
            m = T[n] if o.name == "tapa" else C[n] if o.name == "cuerpo" else None
            if m: p.material_slots[0].link = "OBJECT"; p.material_slots[0].material = m
    for o in base: o.hide_render = True
    render(nombre, *camara, carpeta)
    for p in out: O.remove(p)
    vestir(FICHA["inicial"])


def leer(f): i = bpy.data.images.load(str(f), check_existing=False); i.colorspace_settings.name = "Non-Color"; x, y = i.size; a = np.array(i.pixels[:], np.float32).reshape(y, x, 4); bpy.data.images.remove(i); return a


for n in VAR:
    if n in QUE: vestir(n); O["tapa"].data.materials[0] = T[n]; render(n, (.10, -.36, .155), (0, 0, H*.49), 84, (900, 1300), SAL2 if n in C else SAL)
vestir(FICHA["inicial"])
if "fila" in QUE: fila("fila", LISOS, PASO, (0, -.62, .165), (0, 0, H*.50), 72, (1550, 920))
if "fila_pintados" in QUE: fila("fila_pintados", PIN, PASO, (0, -.80, .19), (0, 0, H*.50), 72, (2000, 900), carpeta=SAL2)
for n, f in FOTOS.items():
    if n not in QUE: continue
    fila(n, f["orden"], f["paso"]*crudo("tapa_diametro")*MM, tuple(f["camara"]), tuple(f["mira"]), f["lente"], tuple(f["px"]), carpeta=SAL2); r = SAL2 / f"{n}.png"
    a, b = leer(ENV / "referencias" / f["foto"]), leer(r); y0, y1 = f["recorte"]; h = a.shape[0]; a, b = a[h - y1:h - y0], b[h - y1:h - y0]; a = np.concatenate([b, a], 0) if a.shape[1] > a.shape[0] else np.concatenate([a, b], 1)
    i = bpy.data.images.new("hoja", a.shape[1], a.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(a.ravel()); i.filepath_raw = str(r); i.file_format = "PNG"; i.save(); print("OK hoja", n)
