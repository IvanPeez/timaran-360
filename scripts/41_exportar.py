"""Fase 5b: malla liviana, texturas android e ios y exportacion a GLB y USDZ.
Uso: blender -b --factory-startup --python scripts/41_exportar.py -- azul rosa   (sin nombres: todas; despues de 40_hornear.py)"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from comun import RAIZ, MM, m, crudo
import atlas as at
D = at.D
SAL = RAIZ / "export" / "final"; HOR = SAL / "horneado"; TX = SAL / "texturas"; TX.mkdir(parents=True, exist_ok=True)
FICHA = json.loads((AQUI / "materiales.json").read_text(encoding="utf-8"))
L, VIS = at.LADO, at.vistas()
# nombre, sombra minima, fuerza del tinte, tipo de mezcla, rugosidad, indice (menor = triangulos de reflejo menos blancos)
VARIANTES = (("android", .50, 1.15, .22, .10, 1.45), ("ios", .42, 1.42, 1., .16, 1.35))


# ---------- malla ----------
def exterior():
    """Triangulos del exterior con normales y uv. Cada columna usa su propia tira de textura."""
    M = D.Malla(); et = []                                   # et: vista de cada cara
    def marcar(v): et.extend([v]*(len(M.c) - len(et)))
    S1 = m("saliente_puntas"); h = np.array(crudo("puntas_saliente_hombro"))*MM
    for i in range(len(D.FZ) - 1):
        for j in range(D.NC):
            if j < 8 and 4 <= i < 7: continue
            if i < 9: D.celda(M, j, i, S1)
            elif i == 9: D.celda(M, j, i, h[0], crudo("puntas_altura_cima_hombro"))
            else: D.celda(M, j, i, h[1])
            marcar(f"c{j}")
    D.panel(M); marcar("panel")
    ang = [D.COL[j] + (D.SIG[j] - D.COL[j])*u for j in range(D.NC) for u in D.PARTES]
    def sec(z, a, b, n): return [np.array([*map(float, D.curva(np.array(t), a, b, n)), z]) for t in ang]
    def tira(p, q, g): M.tira(p, q, g); et.extend(f"c{k//4}" for k in range(len(p)))
    r = m("base_radio_canto"); prev = D.anillo(D.FZ[0])
    for t in np.linspace(0, np.pi/2, 4)[1:]:
        q = sec(D.FZ[0]*(1 - np.sin(t)), D.A - r*(1 - np.cos(t)), D.B - r*(1 - np.cos(t)), D.N); tira(q, prev, "pie"); prev = q
    prev = D.anillo(D.FZ[-1]); kk = np.searchsorted(D.TAB[:, 0], D.FZ[-1])
    for k in np.linspace(kk, len(D.TAB) - 1, 10).astype(int)[1:]:
        q = sec(*D.TAB[k]); tira(prev, q, "cuello"); prev = q
    assert len(et) == len(M.c), "hay caras sin vista"
    o = M.objeto("ext", bpy.data.materials.new("x")); me = o.data
    P, N, UV = [], [], []
    v = np.array(M.v); nl = np.array([x.vector[:] for x in me.corner_normals])
    for f, e in zip(me.polygons, et):
        ls = list(f.loop_indices); ids = list(f.vertices); uv = at.uv(v[ids], VIS[e])
        for a in range(1, len(ls) - 1):
            t = (0, a, a + 1); P.append(v[[ids[x] for x in t]]); N.append(nl[[ls[x] for x in t]]); UV.append(uv[list(t)])
    bpy.data.objects.remove(o)
    return np.array(P), np.array(N), np.array(UV)


def atras():
    """Cara lejana vista por dentro, simplificada a 4 triangulos por punta. Va primero: queda detras de todo."""
    P, N, UV = [], [], []; X, Y, W, H = at.ATRAS; zt = m("alto_vidrio_sin_tapa")
    al = [m("saliente_puntas")]*9 + [x*MM for x in crudo("puntas_saliente_hombro")]
    for i in range(len(D.FZ) - 1):
        for j in range(D.NC):
            if j < 8 and 4 <= i < 7: continue
            a0, a1, z0, z1 = D.COL[j], D.SIG[j], D.FZ[i], D.FZ[i+1]; ac, zc = (a0 + a1)/2, (z0 + z1)/2
            q = [D.sup(a0, z0), D.sup(a1, z0), D.sup(a1, z1), D.sup(a0, z1)]; fl = np.linalg.norm(D.sup(ac, zc) - (D.sup(a0, zc) + D.sup(a1, zc))/2)
            ap = D.sup(ac, zc) + D.normal(ac, zc)*(al[i] - max(fl - .1*MM, 0) - .15*MM)      # un pelo por dentro del exterior
            for k in range(4):
                t = np.array([q[(k+1) % 4], q[k], ap]); n = np.cross(t[1] - t[0], t[2] - t[0])
                P.append(t); N.append([n/np.linalg.norm(n)]*3)
                UV.append([((X + W*(k + .5)/4)/L, (Y + H*p[2]/zt)/L) for p in t])
    return np.array(P), np.array(N), np.array(UV)


def piso():
    """Fondo interior de la base gruesa."""
    X, Y, W, H = at.FONDO; cs = D.cavidad(); P, N, UV = [], [], []
    an = np.linspace(0, 2*np.pi, 48, endpoint=False)
    an = np.arctan2(np.sin(an), np.cos(an))
    an_ = [[np.array([*map(float, D.curva(np.array(t), a, b, n)), z]) for t in an] for z, a, b, n in (cs[-7], cs[-5], cs[-3], cs[-1])]
    def mete(t, r):
        n = np.cross(t[1] - t[0], t[2] - t[0]); P.append(t); N.append([n/np.linalg.norm(n)]*3); UV.append([((X + W*.5)/L, (Y + 4 + (H - 8)*x)/L) for x in r])
    for k in range(3):
        for s in range(48):
            a, b = an_[k], an_[k+1]; e = (s + 1) % 48; u0, u1 = 1 - k/4, 1 - (k+1)/4
            mete(np.array([a[s], a[e], b[e]]), (u0, u0, u1)); mete(np.array([a[s], b[e], b[s]]), (u0, u1, u1))
    c = np.array([0, 0, an_[-1][0][2]])
    for s in range(48): mete(np.array([an_[-1][s], an_[-1][(s+1) % 48], c]), (.25, .25, 0))
    return np.array(P), np.array(N), np.array(UV)


def objeto(nombre, partes, mat):
    P, N, UV = (np.concatenate([p[k] for p in partes]) for k in range(3))
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(P.reshape(-1, 3).tolist(), [], np.arange(len(P)*3).reshape(-1, 3).tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV.astype(np.float32).ravel())
    me.shade_smooth(); me.normals_split_custom_set(N.reshape(-1, 3).tolist()); me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o); return o


# ---------- textura ----------
def srgb(c): return np.where(c <= .0031308, c*12.92, 1.055*np.clip(c, 1e-9, None)**(1/2.4) - .055)


def lineal(c): return np.where(c <= .04045, c/12.92, ((np.clip(c, 0, None) + .055)/1.055)**2.4)


def descomponer(c, claro, op, mezcla, som=(.55, .57, 1.), ganancia=(1, .94, .82), suma=(.07, .03, 0)):
    """Imagen sobre fondo claro -> color y opacidad minima que la reproducen encima de ese fondo.
    mezcla: 0 = el visor mezcla en sRGB (navegador), 1 = mezcla en luz lineal (iPhone). Sin esto el azul sale lavado."""
    t = np.clip(srgb(np.clip(c, 0, None))/srgb(np.array(at.BLANCO)), 0, 1)
    # las sombras de la refraccion dependen del cuarto: se dejan suaves y azuladas, nunca grises ni negras
    lum = t.max(-1, keepdims=True)
    t = np.where(lum < claro, t + (claro - lum)*np.array(som)*.85, t)
    t = np.clip(t, 0, 1)**op
    tl = lineal(t)
    a = np.clip(1 - ((1 - mezcla)*t.min(-1) + mezcla*tl.min(-1)), .10, .98)[..., None]
    col = np.clip(((1 - mezcla)*np.clip((t - (1 - a))/a, 0, 1) + mezcla*srgb(np.clip((tl - (1 - a))/a, 0, 1))), 0, 1)*np.array(ganancia) + np.array(suma)
    br = np.clip((srgb(np.clip(c, 0, 1.2)).max(-1) - srgb(np.array(at.BLANCO)) - .015)/.08, 0, 1)[..., None]*.8      # destellos
    A = br + a*(1 - br); C = (br + col*a*(1 - br))/A
    return np.concatenate([C, A], -1)


def aristas(T, contorno=0.):
    """Lineas claras y finas en las uniones y cantos de cada punta, con fuerza desigual, como en las fotos."""
    luz = np.zeros((L, L), np.float32); rng = np.random.default_rng(4)
    al = [m("saliente_puntas")]*9 + [x*MM for x in crudo("puntas_saliente_hombro")]
    cima = [.5]*9 + [crudo("puntas_altura_cima_hombro"), .5]
    for j in range(D.NC):
        v = VIS[f"c{j}"]; x, y = v["en"]; W, H = v["px"]
        for i in range(len(D.FZ) - 1):
            if j < 8 and 4 <= i < 7: continue
            a0, a1, z0, z1 = D.COL[j], D.SIG[j], D.FZ[i], D.FZ[i+1]; ac, zc = (a0 + a1)/2, z0 + (z1 - z0)*cima[i]
            fl = np.linalg.norm(D.sup(ac, zc) - (D.sup(a0, zc) + D.sup(a1, zc))/2)
            ap = D.sup(ac, zc) + D.normal(ac, zc)*(al[i] - max(fl - .1*MM, 0)); s = np.linspace(0, 1, 260)
            q = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]
            for k in range(4):
                (b0, c0), (b1, c1) = q[k], q[(k+1) % 4]
                borde = np.array([D.sup(b0 + (b1 - b0)*t, c0 + (c1 - c0)*t) for t in s[::13]])
                borde = np.stack([np.interp(s, s[::13], borde[:, e]) for e in range(3)], -1)
                canto = D.sup(*q[k])*(1 - s[:, None]) + ap*s[:, None]
                for P, f in ((borde, .42), (canto, .26)):
                    f = f*rng.uniform(.35, 1.2)*(.65 + .35*np.sin(s*rng.uniform(3, 7) + rng.uniform(0, 6)))
                    c = at.uv(P, v)*L - .5
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            X, Y = np.round(c[:, 0]).astype(int) + dx, np.round(c[:, 1]).astype(int) + dy
                            ok = (X >= x - 2) & (X < x + W + 2) & (Y >= y - 2) & (Y < y + H + 2)
                            w = np.exp(-((X - c[:, 0])**2 + (Y - c[:, 1])**2)/.7)*f
                            np.maximum.at(luz, (Y[ok], X[ok]), w[ok])
    if contorno:                                             # filo oscuro junto al brillo: define el vidrio transparente
        lado = np.maximum(np.roll(luz, (-3, 2), (0, 1)), np.roll(luz, (-2, 3), (0, 1)))
        o = np.clip(lado*contorno, 0, .75)[..., None]; A = o + T[..., 3:]*(1 - o)
        T[..., :3] = (np.array([.36, .36, .40])*o + T[..., :3]*T[..., 3:]*(1 - o))/A; T[..., 3:] = A
        luz = luz*1.5
    b = np.clip(luz, 0, .6 if not contorno else .85)[..., None]; A = b + T[..., 3:]*(1 - b)
    T[..., :3] = (np.array([.95, .96, 1.])*b + T[..., :3]*T[..., 3:]*(1 - b))/A; T[..., 3:] = A


def png(T, f):
    """PNG RGBA con el mejor filtro por fila y compresion maxima (Blender los guarda casi sin comprimir)."""
    import struct, zlib
    a = np.round(T[::-1]*255).astype(np.int16); h, w = a.shape[:2]; a = a.reshape(h, -1)
    iz = np.pad(a, ((0, 0), (4, 0)))[:, :-4]; ar = np.pad(a, ((1, 0), (0, 0)))[:-1]; ai = np.pad(ar, ((0, 0), (4, 0)))[:, :-4]
    pa, pb, pc = abs(ar - ai), abs(iz - ai), abs(iz + ar - 2*ai)
    pt = np.where((pa <= pb) & (pa <= pc), iz, np.where(pb <= pc, ar, ai))
    F = np.stack([a, a - iz, a - ar, a - (iz + ar)//2, a - pt]).astype(np.uint8)
    k = np.abs(F.astype(np.int8).astype(int)).sum(2).argmin(0)
    d = np.concatenate([k[:, None].astype(np.uint8), F[k, np.arange(h)]], 1).tobytes()
    ch = lambda t, x: struct.pack(">I", len(x)) + t + x + struct.pack(">I", zlib.crc32(t + x))
    f.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ch(b"sRGB", b"\0") + ch(b"IDAT", zlib.compress(d, 9)) + ch(b"IEND", b""))


def pintar(nombre, claro, op, mezcla, hor, d):
    neutro = {} if d.get("tinte") is None else dict(som=d["sombra"], ganancia=(1, 1, 1), suma=(0, 0, 0))
    z = np.load(HOR / f"{hor}.npz"); T = np.zeros((L, L, 4), np.float32); T[..., :3] = (.8, .8, .95)
    for k, v in VIS.items():
        q = descomponer(z[k], claro, op*((1.2 if mezcla == 1 else .92) if k == "panel" else 1.), mezcla, **neutro); x, y = v["en"]; W, H = v["px"]; g = at.SEP
        T[y - g:y + H + g, x - g:x + W + g] = np.pad(q, ((g, g), (g, g), (0, 0)), "edge")
    aristas(T, d.get("contorno", 0.))
    tin = np.array(d.get("tinte") or FICHA["vidrio_tinte"]); zt = crudo("alto_vidrio_sin_tapa")
    X, Y, W, H = at.ATRAS; zs = np.linspace(0, zt, H)
    base = srgb(np.stack([np.interp(zs, tin[:, 0], tin[:, k]) for k in (1, 2, 3)], -1))
    fa = .72*d.get("atras", 1)
    for k, tono in enumerate((.55, .86, 1.0, .78)):
        t = base*tono; a = np.clip(1 - t.min(-1), .05, .9)[:, None]*.72*d.get("atras", 1)
        col = np.clip((base*tono - (1 - a/fa))/(a/fa), 0, 1)*.7 + .3*base
        T[Y - 3:Y + H + 3, X + W*k//4:X + W*(k+1)//4] = np.pad(np.concatenate([col, a], -1), ((3, 3), (0, 0)), "edge")[:, None]
    X, Y, W, H = at.FONDO; s = np.linspace(0, 1, H)[:, None]
    T[Y:Y + H, X:X + W] = np.concatenate([np.broadcast_to(d.get("interior", [.62, .63, .85]), (H, 3)), .16 + .22*s], -1)[:, None]
    if neutro:                                               # donde casi no hay opacidad el color no se nota: menos detalle, menos peso
        q = np.select([T[..., 3:] < .25, T[..., 3:] < .45], [32, 16], 6); T[..., :3] = np.round(np.clip(T[..., :3], 0, 1)*255/q)*q/255
        T[..., 3:] = np.round(T[..., 3:]*255/6)*6/255
    # menos escalones = PNG mas liviano, sin diferencia visible
    T = np.clip(T if neutro else np.round(np.clip(T, 0, 1)*255/6)*6/255, 0, 1)
    f = TX / f"{nombre}.png"
    png(T, f)
    r = bpy.data.images.load(str(f)); r.alpha_mode = "CHANNEL_PACKED"; return r


def material(nombre, color=(1, 1, 1), rug=.05, img=None, ior=1.5, metal=0.):
    mt = bpy.data.materials.new(nombre); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rug; b.inputs["IOR"].default_value = ior; b.inputs["Metallic"].default_value = metal
    mt.use_backface_culling = True
    if img:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"]); mt.surface_render_method = "BLENDED"
    return mt


def exportar(objs, f):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    if f.suffix == ".glb": bpy.ops.export_scene.gltf(filepath=str(f), use_selection=True, export_yup=True, export_extras=False)
    else: bpy.ops.wm.usd_export(filepath=str(f), selected_objects_only=True, export_materials=True, generate_preview_surface=True,
                                convert_orientation=True, export_global_forward_selection="NEGATIVE_Z", export_global_up_selection="Y")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    u = bpy.context.scene.unit_settings; u.system, u.scale_length = "METRIC", 1
    ext = exterior(); partes = [atras(), piso(), ext]          # orden de dibujo: de atras hacia adelante
    tapa, *_ = D.tapa(material("tapa_negra", FICHA["tapa_color"], .10), 3, ((1, 0), (.62, 1)), 16)
    va = D.valvula(material("valvula_plastico", (.62, .64, .82), .35)); tu = D.tubo(material("tubo_plastico", (.42, .43, .62), .30))
    base = [o.data.materials[0] for o in (tapa, va, tu)]
    pedidas = [x for x in sys.argv[sys.argv.index("--") + 1:] if x in FICHA["variantes"]] if "--" in sys.argv else []
    v = None
    for col in pedidas or sorted(FICHA["variantes"], key=lambda k: k == "azul"):   # azul al final: es el que queda puesto en el .blend
        d = FICHA["variantes"][col]; ms = list(base)
        if "tapa" in d: c, me, ru = d["tapa"]; ms[0] = material(f"tapa_{col}", c, ru, metal=me)
        if "plastico" in d: ms[1] = material(f"valvula_{col}", d["plastico"], .35); ms[2] = material(f"tubo_{col}", np.array(d["plastico"])*.75, .30)
        for o, mt in zip((tapa, va, tu), ms): o.data.materials[0] = mt
        for var, claro, op, mezcla, rug, ior in VARIANTES:
            if v: bpy.data.objects.remove(v)
            if "opaco" in d: v = objeto("vidrio", [ext], material(f"vidrio_{col}", d["opaco"], .08))
            else: v = objeto("vidrio", partes, material(f"vidrio_{col}_{var}", rug=rug, ior=ior, img=pintar(f"vidrio_{col}_{var}", d.get("sombra_minima", claro), op*d.get("fuerza", 1), mezcla, d.get("horneado", col), d)))
            objs = [v, tapa, va, tu]
            exportar(objs, SAL / f"envase_{col}_{var}{'.glb' if var == 'android' else '.usdz'}")
        print("OK", col, "tris", sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons))
    if not pedidas:
        for m in bpy.data.materials: m.use_fake_user = True          # conserva los materiales de todos los colores
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(RAIZ / "blender" / "envase_ar_trabajo.blend"))


if __name__ == "__main__": main()
