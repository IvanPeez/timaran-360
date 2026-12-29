"""Fase 5 de Rassas: malla ligera, trenzado en textura y exportacion de un color a GLB (Android y web) y USDZ (iPhone).
Uso: blender -b envases/envase-02/blender/envase_trabajo.blend --python envases/envase-02/scripts/41_exportar.py -- --envase envase-02 --color rojo   (despues de 30_materiales.py)"""
import importlib.util, struct, sys, zlib
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
AQUI = Path(__file__).resolve().parent; sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, crudo


def cargar(n): e = importlib.util.spec_from_file_location("m" + n[:2], AQUI / n); m = importlib.util.module_from_spec(e); e.loader.exec_module(m); return m


V, T, M = cargar("10_muestra_vidrio.py"), cargar("20_detalle.py"), cargar("30_materiales.py"); C = sys.argv[sys.argv.index("--color") + 1]; d = M.FICHA["variantes"][C]
SAL = ENV / "export" / "final"; V.TX = TX = SAL / "texturas"; TX.mkdir(parents=True, exist_ok=True)
TESELA, LADOS, ARCO, PASO_S, PASO = 256, 15, 240, .9, 2.2      # textura del trenzado (px); lados, arco (grados) y paso (mm) del cordon ligero


def png(a, f):
    """PNG con el mejor filtro por fila y compresion maxima: misma imagen, menos peso. a: alto x ancho x canales, 0 a 1, de abajo hacia arriba."""
    a = np.round(np.clip(a[::-1], 0, 1)*255).astype(np.int16); h, w, k = a.shape; a = a.reshape(h, -1)
    iz = np.pad(a, ((0, 0), (k, 0)))[:, :-k]; ar = np.pad(a, ((1, 0), (0, 0)))[:-1]; ai = np.pad(ar, ((0, 0), (k, 0)))[:, :-k]
    pa, pb, pc = abs(ar - ai), abs(iz - ai), abs(iz + ar - 2*ai); pt = np.where((pa <= pb) & (pa <= pc), iz, np.where(pb <= pc, ar, ai))
    F = np.stack([a, a - iz, a - ar, a - (iz + ar)//2, a - pt]).astype(np.uint8); q = np.abs(F.astype(np.int8).astype(int)).sum(2).argmin(0)
    z = np.concatenate([q[:, None].astype(np.uint8), F[q, np.arange(h)]], 1).tobytes(); ch = lambda t, x: struct.pack(">I", len(x)) + t + x + struct.pack(">I", zlib.crc32(t + x))
    f.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[k], 0, 0, 0)) + ch(b"IDAT", zlib.compress(z, 9)) + ch(b"IEND", b""))


def leer(f):
    i = bpy.data.images.load(str(f), check_existing=False); w, h = i.size; a = np.empty(w*h*4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h, w, 4)


def tesela(color):
    """Un rombo del trenzado, que se repite: relieve (normales) y color con los huecos oscurecidos. Misma formula que 20_detalle.py."""
    x = (np.arange(TESELA) + .5)/TESELA; u, v = np.meshgrid(x, x); a, b = np.cos(np.pi*(u + v))**2, np.cos(np.pi*(u - v))**2
    rel = np.clip(np.maximum(a**3, b**3) + .35*(a*b)**2, 0, 1.2); h = rel*crudo("trenza_relieve"); mm = (2*np.pi*crudo("cordon_radio")/crudo("trenza_rombos"), crudo("trenza_paso"))
    dv, du = ((np.roll(h, -1, e) - np.roll(h, 1, e))*TESELA/2/mm[e] for e in (0, 1)); n = np.stack([-du, -dv, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    png(n/2 + .5, TX / "trenza_relieve.png") if C == "transparente" or not (TX / "trenza_relieve.png").exists() else None
    ao = .30 + .70*np.clip(rel/.75, 0, 1)**.8; png(V.srgb(np.array(color)*ao[..., None]), TX / f"trenza_{C}.png"); return TX / "trenza_relieve.png", TX / f"trenza_{C}.png"


def cordon():
    """Tubo liso sobre el mismo eje del cordon detallado, solo la parte que se ve, con uv en rombos."""
    T.MUESTRAS = 12; p = T.eje_cordon(); c, r = p[:, :3], p[:, 3]; r0 = crudo("cordon_radio"); s = T.largo(c)
    t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; U = c*[1, 1, 0]; U /= np.linalg.norm(U, axis=1)[:, None]; U -= t*(U*t).sum(1)[:, None]; U /= np.linalg.norm(U, axis=1)[:, None]; W = np.cross(t, U)
    esc = np.maximum(r/r0, .45); fase = np.cumsum(np.diff(s, prepend=0)/(crudo("trenza_paso")*esc)); fin = T.largo(np.array(T.curva([[np.cos(np.radians(a))*14, np.sin(np.radians(a))*14, z] for a, z in crudo("remate_s")], 200)))[-1]
    k = [0]
    while k[-1] < len(s) - 1: k.append(min(max(int(np.searchsorted(s, s[k[-1]] + (PASO_S if s[k[-1]] < fin + 3 else PASO))), k[-1] + 1), len(s) - 1))
    g = np.radians(np.linspace(-ARCO/2, ARCO/2, LADOS)); rr = r - .35*crudo("trenza_relieve")*esc; n = crudo("trenza_rombos")
    P = np.concatenate([c[i] + rr[i]*(np.outer(np.cos(g), U[i]) + np.outer(np.sin(g), W[i])) for i in k]); uv = np.array([(fase[i], -x*n/(2*np.pi)) for i in k for x in g])
    F = [(a*LADOS + j, a*LADOS + j + 1, (a+1)*LADOS + j + 1, (a+1)*LADOS + j) for a in range(len(k) - 1) for j in range(LADOS - 1)]
    m = len(P); P = np.concatenate([P, c[[0, -1]]]); uv = np.concatenate([uv, [(fase[0], 0), (fase[-1], 0)]]); f = (len(k) - 1)*LADOS   # tapas de las puntas
    F += [(m, j + 1, j) for j in range(LADOS - 1)] + [(m + 1, f + j, f + j + 1) for j in range(LADOS - 1)]; return P, F, uv


def fundir(fotos, o):
    """Donde la superficie gira de una vista a otra mezcla las dos fotos poco a poco: sin esto se ve un corte en el hombro."""
    me = o.data; vs = [v.co.copy() for v in me.vertices]; nv = [v.normal.copy() for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]; arbol = BVHTree.FromPolygons(vs, ps); G = 3; out = {}
    def muestra(n, p):
        r, u, a, b, cv, _ = V.VIS[n]; f = fotos[n]; h, w = f.shape[:2]; x = np.clip((p @ np.array(r) + a)*V.esc(n) - .5, 0, w - 1.001); y = np.clip((p @ np.array(u) - cv + b)*V.esc(n) - .5, 0, h - 1.001)
        i, j = y.astype(int), x.astype(int); s, t = (y - i)[..., None], (x - j)[..., None]; return (f[i, j]*(1 - t) + f[i, j + 1]*t)*(1 - s) + (f[i + 1, j]*(1 - t) + f[i + 1, j + 1]*t)*s
    for n, (r, u, a, b, cv, _) in V.VIS.items():
        r, u = np.array(r, float), np.array(u, float); at = np.cross(r, u); H, W = fotos[n].shape[:2]; gy, gx = np.arange(0, H + G, G), np.arange(0, W + G, G); P = np.zeros((len(gy), len(gx), 3)); Q = np.zeros_like(P); ok = np.zeros(P.shape[:2]); d = Vector(-at)
        for i, y in enumerate(gy):
            for j, x in enumerate(gx):
                q, _, k, _ = arbol.ray_cast(Vector((r*((x + .5)/V.esc(n) - a) + u*((y + .5)/V.esc(n) - b + cv) + at*300)*V.MM), d)
                if q is None: continue
                pe = poly_3d_calc([vs[z] for z in ps[k]], q); P[i, j] = np.array(q)/V.MM; Q[i, j] = np.abs(sum((nv[z]*e for z, e in zip(ps[k], pe)), Vector())); ok[i, j] = 1
        yy, xx = np.meshgrid(np.arange(H)/G, np.arange(W)/G, indexing="ij"); i, j = yy.astype(int), xx.astype(int); s, t = (yy - i)[..., None], (xx - j)[..., None]
        sube = lambda A: (A[i, j]*(1 - t) + A[i, j + 1]*t)*(1 - s) + (A[i + 1, j]*(1 - t) + A[i + 1, j + 1]*t)*s
        lleno = sube(ok[..., None])[..., 0] > .999; p, w = sube(P), sube(Q)**6; w /= np.maximum(w.sum(-1, keepdims=True), 1e-9)          # las dos fotos pesan igual justo en la union
        vert = np.where((p[..., 2:] > V.H/2) if n in ("frente", "lado") else np.full(p[..., 2:].shape, n == "arriba"), muestra("arriba", p), muestra("base", p))
        out[n] = np.where(lleno[..., None], muestra("lado", p)*w[..., :1] + muestra("frente", p)*w[..., 1:2] + vert*w[..., 2:], fotos[n]).astype(np.float32)
    return out


def tapa():
    o = T.tapa(); lim = 11*len(V.F.circulo(1, 0)); me = o.data; v0 = [tuple(x.co/V.MM) for x in me.vertices[:lim]]; f0 = [tuple(p.vertices) for p in me.polygons if max(p.vertices) < lim]; bpy.data.objects.remove(o)
    P, F, uv = cordon(); o = V.F.objeto("tapa", v0 + [tuple(x) for x in P], f0 + [tuple(i + lim for i in f) for f in F], .1); o.name = "tapa"; me = o.data; assert len(me.polygons) == len(f0) + len(F)
    todo = np.concatenate([np.zeros((lim, 2)), uv]); lo = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lo); me.uv_layers.new(name="UVMap").data.foreach_set("uv", todo[lo].astype(np.float32).ravel())
    for e in me.edges:
        if e.vertices[0] >= lim: e.use_edge_sharp = False
    c, metal, rug = d.get("tapa_visor", d["tapa"]); me.materials.clear(); me.materials.append(V.material(f"tapa_{C}", Base_Color=(*c, 1), Metallic=float(metal), Roughness=max(rug, .06)))
    c, metal, rug = d.get("cordon_visor", d["cordon"]); fn, fc = tesela(c); mt = V.material(f"cordon_{C}", Metallic=float(metal), Roughness=rug); nt = mt.node_tree; b = nt.nodes["Principled BSDF"]; N, L = nt.nodes.new, nt.links.new
    a, q, nm = N("ShaderNodeTexImage"), N("ShaderNodeTexImage"), N("ShaderNodeNormalMap"); a.image = bpy.data.images.load(str(fc)); q.image = bpy.data.images.load(str(fn)); q.image.colorspace_settings.name = "Non-Color"
    L(a.outputs["Color"], b.inputs["Base Color"]); L(q.outputs["Color"], nm.inputs["Color"]); L(nm.outputs[0], b.inputs["Normal"]); me.materials.append(mt)
    me.polygons.foreach_set("material_index", np.array([int(p.vertices[0] >= lim) for p in me.polygons], np.int32)); me.update(); return o


M.aplicar(C); O = bpy.data.objects; real, val, tub, alta = (O[n] for n in ("vidrio", "valvula", "tubo", "tapa")); alta.name = "tapa_alta"; real.name = "vidrio_real"; alta.hide_render = True
t, piel = tapa(), V.piel(); objs = [piel, t]; piel.hide_render = t.hide_render = True          # que no tapen el vidrio real al hornear
if "opaco" in d:
    c, metal, rug = d.get("opaco_visor", d["opaco"]); mats = [V.material(f"vidrio_{C}", Base_Color=(*c, 1), Metallic=float(metal), Roughness=rug)]*2
else:
    dentro = "tinte" in d                                    # vidrio de color: valvula y tubo van pintados en la textura, porque la mezcla del visor los taparia
    val.hide_render = tub.hide_render = not dentro; fotos = fundir(V.hornear(real, real.data.materials[0]), piel); mats = []
    for v, mez, fz in (("android", 0, 1.), ("ios", 1, 1.15)):
        V.pintar(f"{C}_{v}", fotos, mez, fz, (.30, .02, .02) if dentro else (.84, .89, .90)); f = TX / f"{C}_{v}.png"; png(leer(f), f)
        i = bpy.data.images.load(str(f), check_existing=False); i.alpha_mode = "CHANNEL_PACKED"; mats.append(V.material(f"vidrio_{C}_{v}", i, Roughness=.04, IOR=1.5))
    if not dentro:
        for o in (val, tub): o.data.materials.clear(); o.data.materials.append(V.material("plastico", Base_Color=(.62, .64, .65, 1), Roughness=.3)); objs.append(o)
piel.name = "vidrio"
for o in objs:                                               # visibles todas: el USDZ omite lo que este oculto al renderizar
    o.hide_render = False; viejo = bpy.data.meshes.get(o.name)
    if viejo and viejo != o.data: viejo.name = o.name + "_previa"
    o.data.name = o.name
for mt, ext in zip(mats, ("android.glb", "ios.usdz")): piel.data.materials.clear(); piel.data.materials.append(mt); V.exportar(objs, SAL / f"envase_{C}_{ext}")
print("TRIS", C, sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons), {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs})
