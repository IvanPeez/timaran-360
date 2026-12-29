"""Fase 5 del cintura: version ligera con la rosca y los puntitos de la base. Fotografia el cristal de la fase 4 con refraccion real y pinta esas fotos en una piel ligera (el metodo aprobado en la fase 2).
Salen export/final/envase_transparente_android.glb y _ios.usdz. Uso, despues de 30_materiales.py:
blender -b envases/envase-04/blender/envase_trabajo.blend --python envases/envase-04/scripts/41_exportar.py -- --envase envase-04 [--solo-malla] [--reusar]
--reusar: no repite las fotos si solo cambia la pintura (materiales.json: tinte_visor)."""
import importlib.util, json, struct, sys, zlib
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
AQUI = Path(__file__).resolve().parent; sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, MM, crudo


def cargar(n): e = importlib.util.spec_from_file_location("m" + n[:2], AQUI / n); m = importlib.util.module_from_spec(e); e.loader.exec_module(m); return m


V, G = cargar("10_muestra_vidrio.py"), cargar("20_detalle.py"); R, D, H, T, ESC, M = V.R, V.D, V.H, V.T, V.ESC, V.M
SAL = ENV / "export" / "final"; V.TX = TX = SAL / "texturas"; TX.mkdir(parents=True, exist_ok=True)
V.TONO = json.loads((ENV / "materiales.json").read_text(encoding="utf-8"))["tinte_visor"]
V.NIVELES = 127                                                # este envase es liso: con menos niveles el panel sale moteado
VUELTAS, PASO, PUNTOS = 64, .28, 3                             # malla ligera: lados del cuello, paso de la rosca en altura (mm) y puntos por esquina de cada puntito
# el cuello visto desde la izquierda tiene foto propia: la rosca no es simetrica
V.VIS["cuello_izq"] = ((0, -1, 0), (0, 0, 1), V.AY, (T - H + 2)/2, (T + H)/2, (2*V.an + 5*M, M))
assert (T - H + 2)*ESC + 3*M < V.ARR, "la foto del cuello no cabe"


def png(a, f):
    """PNG con el mejor filtro por fila y compresion maxima: misma imagen, menos peso. a: alto x ancho x canales, 0 a 1, de abajo hacia arriba."""
    a = np.round(np.clip(a[::-1], 0, 1)*255).astype(np.int16); h, w, k = a.shape; a = a.reshape(h, -1)
    iz = np.pad(a, ((0, 0), (k, 0)))[:, :-k]; ar = np.pad(a, ((1, 0), (0, 0)))[:-1]; ai = np.pad(ar, ((0, 0), (k, 0)))[:, :-k]
    pa, pb, pc = abs(ar - ai), abs(iz - ai), abs(iz + ar - 2*ai); pt = np.where((pa <= pb) & (pa <= pc), iz, np.where(pb <= pc, ar, ai))
    Q = np.stack([a, a - iz, a - ar, a - (iz + ar)//2, a - pt]).astype(np.uint8); q = np.abs(Q.astype(np.int8).astype(int)).sum(2).argmin(0)
    z = np.concatenate([q[:, None].astype(np.uint8), Q[q, np.arange(h)]], 1).tobytes(); ch = lambda t, x: struct.pack(">I", len(x)) + t + x + struct.pack(">I", zlib.crc32(t + x))
    f.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[k], 0, 0, 0)) + ch(b"IDAT", zlib.compress(z, 9)) + ch(b"IEND", b""))


def leer(f): i = bpy.data.images.load(str(f), check_existing=False); w, h = i.size; a = np.empty(w*h*4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h, w, 4)


def fundir(fotos):
    """Donde la superficie gira de una vista a otra mezcla las dos fotos poco a poco, para que no se vea el corte. Lee el giro en un cuerpo liso, sin rosca ni puntitos."""
    r0 = D["boquilla_diametro"]/2 + crudo("rosca_perfil")[0]/2; b = crudo("boquilla_bisel"); q = np.linspace(0, np.pi/2, 5)
    o = R.F.cuerpo(); k = R.F.objeto("tubo", *R.F.anillos([R.F.circulo(*p) for p in [(r0, H - 2)] + [(r0 - b + b*np.cos(t), T - b + b*np.sin(t)) for t in q]]), .55)
    vs, nv, ps = [], [], []
    for x in (o, k): n0 = len(vs); vs += [v.co.copy() for v in x.data.vertices]; nv += [v.normal.copy() for v in x.data.vertices]; ps += [tuple(i + n0 for i in p.vertices) for p in x.data.polygons]; bpy.data.objects.remove(x)
    arbol = BVHTree.FromPolygons(vs, ps); S = 3; out = {}
    def muestra(n, p):
        r, u, a, b, cv, _ = V.VIS[n]; f = fotos[n]; h, w = f.shape[:2]; x = np.clip((p @ np.array(r) + a)*ESC - .5, 0, w - 1.001); y = np.clip((p @ np.array(u) - cv + b)*ESC - .5, 0, h - 1.001)
        i, j = y.astype(int), x.astype(int); s, t = (y - i)[..., None], (x - j)[..., None]; return (f[i, j]*(1 - t) + f[i, j + 1]*t)*(1 - s) + (f[i + 1, j]*(1 - t) + f[i + 1, j + 1]*t)*s
    for n, (r, u, a, b, cv, _) in V.VIS.items():
        r, u = np.array(r, float), np.array(u, float); at = np.cross(r, u); h, w = fotos[n].shape[:2]; gy, gx = np.arange(0, h + S, S), np.arange(0, w + S, S); P = np.zeros((len(gy), len(gx), 3)); Q = np.zeros_like(P); ok = np.zeros(P.shape[:2]); d = Vector(-at)
        for i, y in enumerate(gy):
            for j, x in enumerate(gx):
                p, _, c, _ = arbol.ray_cast(Vector((r*((x + .5)/ESC - a) + u*((y + .5)/ESC - b + cv) + at*300)*MM), d)
                if p is None: continue
                pe = poly_3d_calc([vs[z] for z in ps[c]], p); P[i, j] = np.array(p)/MM; Q[i, j] = np.abs(sum((nv[z]*e for z, e in zip(ps[c], pe)), Vector())); ok[i, j] = 1
        yy, xx = np.meshgrid(np.arange(h)/S, np.arange(w)/S, indexing="ij"); i, j = yy.astype(int), xx.astype(int); s, t = (yy - i)[..., None], (xx - j)[..., None]
        sube = lambda A: (A[i, j]*(1 - t) + A[i, j + 1]*t)*(1 - s) + (A[i + 1, j]*(1 - t) + A[i + 1, j + 1]*t)*s
        lleno = sube(ok[..., None])[..., 0] > .999; p, g = sube(P), sube(Q)**6; g /= np.maximum(g.sum(-1, keepdims=True), 1e-9)          # las dos fotos pesan igual justo en la union
        vert = np.where(p[..., 2:] > H/2 if n not in ("arriba", "base") else np.full(p[..., 2:].shape, n == "arriba"), muestra("arriba", p), muestra("base", p))
        lado = np.where((p[..., :1] < 0) & (p[..., 2:] > H), muestra("cuello_izq", p), muestra("lado", p)); cara = np.where(p[..., 1:2] < 0, muestra("frente", p), muestra("atras", p))
        out[n] = np.where(lleno[..., None], lado*g[..., :1] + cara*g[..., 1:2] + vert*g[..., 2:], fotos[n]).astype(np.float32)
    return out


def proyectar_cuello(o):
    """Las caras de afuera del cuello toman la foto del lado en que estan, aunque el filete mire hacia arriba o hacia abajo."""
    me = o.data; uv = me.uv_layers.active.data
    for f in me.polygons:
        c = f.center/MM; rad = np.hypot(c[0], c[1])
        if c[2] < H + .01: continue
        if rad < crudo("boca_radio") + .15 and c[2] < T - 1:                    # pared interior: limpia, para que la rosca no se vea repetida
            _, _, a, b, _, (x, y) = V.VIS["arriba"]
            for l in f.loop_indices: uv[l].uv = ((x + a*ESC)/V.LADO, (y + b*ESC)/V.LADO)
            continue
        if c[2] > T - 1 and f.normal[2] > .7: continue
        n = ("lado" if c[0] > 0 else "cuello_izq") if abs(c[0]) > abs(c[1]) else "frente" if c[1] < 0 else "atras"; r, u, a, b, cv, (x, y) = V.VIS[n]
        for l in f.loop_indices: p = np.array(me.vertices[me.loops[l].vertex_index].co)/MM; uv[l].uv = ((x + (p @ r + a)*ESC)/V.LADO, (y + (p @ u - cv + b)*ESC)/V.LADO)


def piel():
    """Solo la cara de afuera, con la boca abierta hasta el hombro."""
    fina = G.AROS, G.puntitos; G.AROS, G.puntitos = 7, lambda: fina[1](PUNTOS); p = G.exterior(VUELTAS, PASO); G.AROS, G.puntitos = fina; R.F.boole(p, R.boca(H + .2), "DIFFERENCE")
    v = np.array([x.co[:] for x in p.data.vertices])/MM; print("PIEL min", v.min(0).round(2), "max", v.max(0).round(2), "abiertas", R.volumen(p)[1]); V.proyectar(p); proyectar_cuello(p); return p


def alisar(fotos, radio=7, umbral=.012):
    """Quita el grano de la foto solo donde el vidrio es liso; los filos, la rosca y los puntitos quedan igual."""
    def media(a):
        for e in (0, 1):
            n = 2*radio + 1; q = np.cumsum(np.pad(a, [(radio + 1, radio) if k == e else (0, 0) for k in range(3)], "edge"), e, dtype=np.float64); a = np.take(q, range(n, q.shape[e]), e) - np.take(q, range(q.shape[e] - n), e); a /= n
        return a
    out = {}
    for n, f in fotos.items():
        m = media(f); d = np.sqrt(np.maximum(media(f.astype(np.float64)**2) - m*m, 0)).max(-1, keepdims=True); p = np.clip(2 - d/umbral, 0, 1); out[n] = (m*p + f*(1 - p)).astype(np.float32)
    return out


def main():
    real = bpy.data.objects["vidrio"]; real.name = real.data.name = "vidrio_real"; cristal = real.data.materials[0]; p = piel()
    print("TRIS", sum(len(f.vertices) - 2 for f in p.data.polygons))
    if "--solo-malla" in sys.argv: return
    p.hide_render = True; cache = TX / "fotos.npz"; hay = "--reusar" in sys.argv and cache.exists(); fotos = dict(np.load(cache)) if hay else V.hornear(real, tuple(V.VIS), cristal); real.hide_render = True
    if not hay:
        fotos = fundir(fotos); np.savez(cache, **fotos)
    fotos = alisar(fotos); p.hide_render = False; p.name = p.data.name = "vidrio"
    for v, mez, fz, ext in (("android", 0, 1.7, "android.glb"), ("ios", 1, 1.6, "ios.usdz")):
        V.pintar(f"transparente_{v}", fotos, mez, fz); f = TX / f"transparente_{v}.png"; png(leer(f), f); i = bpy.data.images.load(str(f), check_existing=False); i.alpha_mode = "CHANNEL_PACKED"
        p.data.materials.clear(); p.data.materials.append(V.material(f"vidrio_{v}", i)); V.exportar([p], SAL / f"envase_transparente_{ext}")


if __name__ == "__main__": main()
