"""Fase 3: puntas, panel, base gruesa, hoyuelos, valvula y tubo.
Uso: blender -b --factory-startup --python scripts/20_detalle.py"""
import importlib.util, sys
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from comun import RAIZ, MM, m, crudo
_e = importlib.util.spec_from_file_location("forma", AQUI / "01_forma_base.py")
forma = importlib.util.module_from_spec(_e); _e.loader.exec_module(forma)
A, B, N, curva = forma.A, forma.B, forma.N, forma.curva

FZ = np.array(crudo("puntas_filas_z"))*MM
CX = np.array(crudo("puntas_columnas_x"))*MM
HOLGURA = .05*MM        # separacion entre vidrio y tapa para que no se solapen caras
ANCHO_ARISTA = .07      # parte de la celda que ocupa la arista redondeada


# ---------- superficie sin puntas ----------
_p = forma.TIPO[::-1].copy(); _p[0, 1:] = A, B, N
_t = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_p[:, 0]), np.diff(_p[:, 1])))])
_q = np.linspace(0, _t[-1], 3000)
TAB = np.column_stack([forma.pchip(_t, _p[:, k], _q, 0 if k else 1) for k in range(4)])
TAB = TAB[TAB[:, 0] <= m("alto_vidrio_sin_tapa") - HOLGURA]


def seccion(z):
    if z <= TAB[0, 0]: return A, B, N
    return tuple(np.interp(z, TAB[:, 0], TAB[:, k]) for k in (1, 2, 3))


def sup(a, z):
    x, y = curva(np.array(a, float), *seccion(z))
    return np.array([float(x), float(y), z])


def normal(a, z):
    h = 1e-4
    n = np.cross(sup(a + h, z) - sup(a - h, z), sup(a, z + h*.1) - sup(a, z - h*.1))
    return n/np.linalg.norm(n)


def columnas():
    """Angulos de los 22 limites: 8 celdas delante, 3 a la derecha, 8 detras, 3 a la izquierda."""
    a = lambda x: np.arccos(np.clip(abs(x)/A, 0, 1)**(N/2))       # primer cuadrante
    q = [a(x) for x in CX]                                         # de pi/2 (centro) a la esquina
    esq = q[-1]
    t = np.linspace(0, esq, 400)
    x, y = curva(t, A, B, N)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    lat = np.interp(s[-1]/3, s, t)                                 # celda central: 2/3 del medio arco a cada lado
    der = [-esq, -lat, lat]
    frente = [-np.pi + v for v in q[::-1]] + [-v for v in q[1:]]    # x de -26.5 a 26.5 con y < 0
    atras = [v for v in q[::-1]] + [np.pi - v for v in q[1:]]
    izq = [np.pi - lat, np.pi + lat]
    out = frente + [-lat, lat] + atras + izq
    return np.array(out)                                           # 9 + 2 + 9 + 2 = 22


COL = columnas(); NC = len(COL)
SIG = np.append(COL[1:], COL[0] + 2*np.pi)


class Malla:
    """Vertices soldados por posicion y normales propias por esquina de cara."""
    def __init__(s): s.v, s.i, s.c, s.n, s.g = [], {}, [], [], []

    def p(s, q):
        k = tuple(np.round(np.asarray(q)*1e7).astype(int))
        if k not in s.i: s.i[k] = len(s.v); s.v.append(tuple(map(float, q)))
        return s.i[k]

    def cara(s, pts, nor=None, grupo=None):
        ids = [s.p(q) for q in pts]
        if len(set(ids)) < 3: return
        if len(set(ids)) < len(ids):
            ok = [k for k in range(len(ids)) if ids[k] != ids[k-1]]
            ids = [ids[k] for k in ok]; nor = [nor[k] for k in ok] if nor is not None else None
        s.c.append(ids); s.n.append(nor); s.g.append(grupo)

    def tira(s, r0, r1, grupo):
        n = len(r0)
        for j in range(n): s.cara((r0[j], r0[(j+1) % n], r1[(j+1) % n], r1[j]), None, grupo)

    def objeto(s, nombre, mat):
        v = np.array(s.v); acum = {}
        fn = []
        for c in s.c:
            q = v[c]; k = np.zeros(3)
            for a in range(1, len(c) - 1): k += np.cross(q[a] - q[0], q[a+1] - q[0])
            fn.append(k)
        for c, k, g in zip(s.c, fn, s.g):
            for i in c: acum[(i, g)] = acum.get((i, g), 0) + k
        me = bpy.data.meshes.new(nombre)
        me.from_pydata(s.v, [], s.c)
        ln = []
        for c, k, g, nn in zip(s.c, fn, s.g, s.n):
            for a, i in enumerate(c):
                q = nn[a] if nn is not None and nn[a] is not None else (acum[(i, g)] if g is not None else k)
                ln.append(tuple(np.asarray(q)/max(np.linalg.norm(q), 1e-30)))
        me.shade_smooth()
        me.normals_split_custom_set(ln)
        me.materials.append(mat)
        at = me.attributes.new("interior", "INT", "FACE")      # marca la cavidad, para darle su propio material
        at.data.foreach_set("value", [int(g in ("interior", "boca")) for g in s.g])
        o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
        return o


# ---------- vidrio ----------
W = ANCHO_ARISTA
PARTES = (0, W, .5, 1 - W)


def borde_h(j, z):
    """Puntos del borde horizontal de la celda j a la altura z, sin el ultimo."""
    return [sup(COL[j] + (SIG[j] - COL[j])*u, z) for u in PARTES]


def anillo(z): return [p for j in range(NC) for p in borde_h(j, z)]


def celda(M, j, i, alto, cima=.5):
    a0, a1, z0, z1 = COL[j], SIG[j], FZ[i], FZ[i+1]
    S = lambda u, v: sup(a0 + (a1 - a0)*u, z0 + (z1 - z0)*v)
    lados = [[S(u, 0) for u in PARTES], [S(1, v) for v in PARTES],
             [S(1 - u, 1) for u in PARTES], [S(0, 1 - v) for v in PARTES]]
    ac, zc = (a0 + a1)/2, z0 + (z1 - z0)*cima
    nc = normal(ac, zc)
    # en las esquinas la cara es muy curva: el saliente se cuenta desde la cuerda de la celda, no desde la curva
    flecha = float(np.linalg.norm(sup(ac, zc) - (sup(a0, zc) + sup(a1, zc))/2))
    punta = sup(ac, zc) + nc*(alto - max(flecha - .1*MM, 0))
    pico = punta + nc*alto*.07                                      # vertice teorico, recortado para redondear
    ar, br, nf = [], [], []
    for k in range(4):
        l, fin = lados[k], lados[(k+1) % 4][0]
        med, d = l[2], fin - l[0]
        c = pico + (med - pico)*.13
        ar.append(c - d*.035); br.append(c + d*.035)
        n = np.cross(l[3] - l[1], c - l[1]); nf.append(n/np.linalg.norm(n))
    for k in range(4):
        l, n = lados[k], nf[k]
        M.cara((l[1], l[2], ar[k]), (n, n, n)); M.cara((l[2], br[k], ar[k]), (n, n, n)); M.cara((l[2], l[3], br[k]), (n, n, n))
        q = (k - 1) % 4; nq = nf[q]; ne = n + nq
        a = lados[q][3]
        M.cara((a, l[0], l[1]), (nq, ne, n)); M.cara((a, l[1], ar[k]), (nq, n, n)); M.cara((a, ar[k], br[q]), (nq, n, nq))
        M.cara((ar[k], br[k], punta), (n, n, nc)); M.cara((br[k], ar[(k+1) % 4], punta), (n, nf[(k+1) % 4], nc))


def panel(M):
    """Hueco de 8 columnas x 3 filas: labio redondeado, pared y fondo liso."""
    i0, i1 = 4, 7
    z0, z1, X = FZ[i0], FZ[i1], CX[-1]
    prof, cur, pared, rad = m("panel_profundidad"), m("panel_fondo_curvatura"), m("panel_ancho_pared"), m("panel_radio_esquina")
    zs = [FZ[i] + (FZ[i+1] - FZ[i])*v for i in range(i0, i1) for v in PARTES] + [z1]
    an = [COL[j] + (SIG[j] - COL[j])*u for j in range(8) for u in PARTES] + [SIG[7]]
    xs = [float(curva(np.array(a), A, B, N)[0]) for a in an]
    valle = lambda x: -float(B*(1 - min(abs(x)/A, 1)**N)**(1/N))
    fondo = lambda x: -(B - prof) + cur*(abs(x)/X)**5
    nx, nz = len(xs), len(zs)
    zc, hz = (z0 + z1)/2, (z1 - z0)/2
    lim = [(k, 0) for k in range(nx)] + [(nx-1, k) for k in range(1, nz)] + [(k, nz-1) for k in range(nx-2, -1, -1)] + [(0, k) for k in range(nz-2, 0, -1)]

    def aro(d, r, h):
        out = []
        for a, b in lim:
            x, z = xs[a]*(X - d)/X, (zs[b] - zc)*(hz - d)/hz
            if r > 0:                                               # esquina redondeada
                ex, ez = abs(x) - (X - d - r), abs(z) - (hz - d - r)
                if ex > 0 and ez > 0:
                    k = r/np.hypot(ex, ez)
                    x, z = np.sign(x)*(X - d - r + ex*k), np.sign(z)*(hz - d - r + ez*k)
            out.append(np.array([x, valle(x) + (fondo(x) - valle(x))*h, z + zc]))
        return out
    perfil = [(0, 0, 0), (.22, 0, .05), (.42, .5, .22), (.62, .8, .55), (.80, 1, .85), (1.05, 1, .97), (1.5, 1, 1)]
    aros = [aro(d*pared, r*rad, h) for d, r, h in perfil]
    for r0, r1 in zip(aros, aros[1:]): M.tira(r0, r1, "panel")
    df = 2.6*pared
    x2 = [x*(X - df)/X for x in xs]; z2 = [zc + (z - zc)*(hz - df)/hz for z in zs]
    G = [[np.array([x, fondo(x), z]) for z in z2] for x in x2]
    M.tira(aros[-1], [G[a][b] for a, b in lim], "panel")
    for a in range(nx-1):
        for b in range(nz-1): M.cara((G[a][b], G[a+1][b], G[a+1][b+1], G[a][b+1]), None, "panel")


def cavidad():
    """Secciones interiores (z, a, b, n) de arriba hacia abajo, a grosor constante del exterior."""
    g, rn, z_top = m("vidrio_grosor_pared"), m("interior_radio_cuello"), TAB[-1, 0]
    r = (TAB[:, 1] + TAB[:, 2])/2
    dz, dr = np.gradient(TAB[:, 0]), np.gradient(r)
    L = np.hypot(dz, dr)
    zi, ai, bi = TAB[:, 0] + g*dr/L, TAB[:, 1] - g*dz/L, TAB[:, 2] - g*dz/L
    ok = (ai > rn + .3*MM) & (bi > rn + .3*MM) & (zi < z_top - g*.9)
    zi, ai, bi, ni = zi[ok], ai[ok], bi[ok], TAB[ok, 3]
    zi = np.maximum.accumulate(zi)
    out = [(z_top, rn, rn, 2), (zi[-1] + 1.2*MM, rn, rn, 2)]
    for k in np.linspace(len(zi)-1, 0, 16).astype(int): out.append((zi[k], ai[k], bi[k], ni[k]))
    rf, z0 = m("interior_radio_fondo"), m("vidrio_grosor_base")
    for z in np.linspace(zi[0], z0 + rf, 5)[1:]: out.append((z, A - g, B - g, N))
    for t in np.linspace(0, np.pi/2, 7)[1:]:
        out.append((z0 + rf*(1 - np.sin(t)), A - g - rf*(1 - np.cos(t)), B - g - rf*(1 - np.cos(t)), N))
    return out


def vidrio(mat):
    M = Malla(); S1 = m("saliente_puntas"); h = np.array(crudo("puntas_saliente_hombro"))*MM
    conteo = {}
    for i in range(len(FZ) - 1):
        for j in range(NC):
            if j < 8 and 4 <= i < 7: continue
            if i < 9: celda(M, j, i, S1)
            elif i == 9: celda(M, j, i, h[0], crudo("puntas_altura_cima_hombro"))
            else: celda(M, j, i, h[1])
            conteo[i] = conteo.get(i, 0) + 1
    panel(M)
    ang = [COL[j] + (SIG[j] - COL[j])*u for j in range(NC) for u in PARTES]
    def sec(z, a, b, n): return [np.array([*map(float, curva(np.array(t), a, b, n)), z]) for t in ang]
    # pie
    r = m("base_radio_canto"); prev = anillo(FZ[0])
    for t in np.linspace(0, np.pi/2, 6)[1:]:
        q = sec(FZ[0]*(1 - np.sin(t)), A - r*(1 - np.cos(t)), B - r*(1 - np.cos(t)), N)
        M.tira(q, prev, "pie"); prev = q
    c = np.zeros(3)
    for k in range(len(prev)): M.cara((prev[(k+1) % len(prev)], prev[k], c), None, "suelo")
    # hombro alto y cuello
    prev = anillo(FZ[-1])
    kk = np.searchsorted(TAB[:, 0], FZ[-1])
    for k in np.linspace(kk, len(TAB)-1, 16).astype(int)[1:]:
        q = sec(*TAB[k]); M.tira(prev, q, "cuello"); prev = q
    # borde superior e interior
    prim = True
    for z, a, b, n in cavidad():
        q = sec(z, a, b, n); M.tira(prev, q, "boca" if prim else "interior"); prev = q; prim = False
    c = np.array([0, 0, prev[0][2]])
    for k in range(len(prev)): M.cara((prev[k], prev[(k+1) % len(prev)], c), None, "interior")
    return M.objeto("vidrio", mat), conteo


# ---------- tapa ----------
def tapa(mat, K=5, ANI=((1, 0), (.72, 1), (.40, 2)), Q=24):
    """K: puntos por lado de celda. ANI: anillos de cada hoyuelo. Q: puntos de los hoyuelos de arriba."""
    M = Malla()
    R, bis, zt = m("tapa_diametro")/2, m("tapa_bisel"), m("alto_total_con_tapa")
    z0, dom = zt - m("tapa_alto"), m("tapa_abombado")
    nc, nf, paso = crudo("hoyuelo_columnas"), crudo("hoyuelo_filas"), m("hoyuelo_paso_z")
    rh, ph = m("hoyuelo_diametro")/2, m("hoyuelo_profundidad")
    esf = (rh*rh + ph*ph)/(2*ph)
    hondo = lambda r: np.sqrt(max(esf**2 - r*r, 0)) - (esf - ph)
    zb = z0 + bis + (m("tapa_alto") - dom - 2*bis - paso*nf)/2      # centrado entre los dos biseles
    assert zb >= z0 + bis - 1e-9, "las filas de hoyuelos no caben en la tapa"
    paso_a = 2*np.pi/nc
    cil = lambda s, z, h=0: np.array([(R - h)*np.sin(s), -(R - h)*np.cos(s), z])      # s = 0 mira al frente
    for i in range(nf):
        for j in range(nc):
            s0, zz = (j - .5)*paso_a, zb + i*paso
            cs, cz = s0 + paso_a/2, zz + paso/2
            u = np.arange(K)/K
            cuad = [(s0 + paso_a*t, zz) for t in u] + [(s0 + paso_a, zz + paso*t) for t in u] + \
                   [(s0 + paso_a*(1 - t), zz + paso) for t in u] + [(s0, zz + paso*(1 - t)) for t in u]
            dirs = [np.arctan2((z - cz)/paso, (s - cs)/paso_a) for s, z in cuad]
            borde = [cil(s, z) for s, z in cuad]
            ant = borde
            for f, _ in ANI:
                q = [cil(cs + np.cos(t)*rh*f/R, cz + np.sin(t)*rh*f, hondo(rh*f)) for t in dirs]
                M.tira(ant, q, "lado" if ant is borde else ("h", i, j)); ant = q
            c = cil(cs, cz, ph)
            for k in range(len(ant)): M.cara((ant[k], ant[(k+1) % len(ant)], c), None, ("h", i, j))
    sg = [(j - .5 + k/K)*paso_a for j in range(nc) for k in range(K)]
    aro = lambda r, z: [np.array([r*np.sin(s), -r*np.cos(s), z]) for s in sg]
    # abajo
    prev = aro(R, zb)
    for t in np.linspace(0, np.pi/2, 5):
        q = aro(R - bis + bis*np.cos(t), z0 + bis - bis*np.sin(t)); M.tira(q, prev, "lado"); prev = q
    for k in range(len(prev)): M.cara((prev[(k+1) % len(prev)], prev[k], np.array([0, 0, z0])), None, "bajo")
    # arriba: bisel, cara abombada y 21 hoyuelos
    prev = aro(R, zb + nf*paso); zr = zt - dom
    for t in np.linspace(0, np.pi/2, 5):
        q = aro(R - bis + bis*np.cos(t), zr - bis + bis*np.sin(t)); M.tira(prev, q, "lado"); prev = q
    rt = R - bis
    alto = lambda x, y: zr + dom*max(1 - (x*x + y*y)/rt**2, 0)
    cen = [(r*MM*np.cos(-np.pi/2 + 2*np.pi*k/n), r*MM*np.sin(-np.pi/2 + 2*np.pi*k/n)) for n, r in crudo("tapa_sup_anillos") for k in range(n)]
    V0 = [(p[0], p[1]) for p in prev]; F = [list(range(len(V0)))]
    Q = 24; loops = []
    for cx, cy in cen:
        b = len(V0); V0 += [(cx + rh*np.cos(2*np.pi*k/Q), cy + rh*np.sin(2*np.pi*k/Q)) for k in range(Q)]
        F.append(list(range(b, b + Q))); loops.append(b)
    esc = 1000                                                       # la triangulacion trabaja mejor en mm
    v2, _, f2, ori, *_ = geometry.delaunay_2d_cdt([Vector(v)*esc for v in V0], [], F, 1, 1e-6)
    exacto = lambda k: np.array([V0[ori[k][0]][0], V0[ori[k][0]][1], alto(*V0[ori[k][0]])])
    for f in f2:
        q = [v2[k]/esc for k in f]; g = sum((Vector(p) for p in q), Vector((0, 0)))/3
        if any((g.x - cx)**2 + (g.y - cy)**2 < (rh*.985)**2 for cx, cy in cen): continue
        q3 = [exacto(k) for k in f]
        if np.cross(q3[1] - q3[0], q3[2] - q3[0])[2] < 0: q3 = q3[::-1]
        M.cara(q3, None, "cara")
    for h, (cx, cy) in enumerate(cen):
        P = lambda r, k: np.array([cx + r*np.cos(2*np.pi*k/Q), cy + r*np.sin(2*np.pi*k/Q), alto(cx + r*np.cos(2*np.pi*k/Q), cy + r*np.sin(2*np.pi*k/Q)) - hondo(r)])
        an = [[P(rh*f, k) for k in range(Q)] for f, _ in ANI]
        for r0, r1 in zip(an, an[1:]): M.tira(r0, r1, ("t", h))
        for k in range(Q): M.cara((an[-1][k], an[-1][(k+1) % Q], P(0, 0)), None, ("t", h))
    return M.objeto("tapa", mat), nf*nc, len(cen)


# ---------- valvula y tubo ----------
def revolucion(M, perfil, n, grupos):
    aros = [[np.array([r*np.cos(t), r*np.sin(t), z]) for t in np.linspace(0, 2*np.pi, n, endpoint=False)] for r, z in perfil]
    for k, (a, b) in enumerate(zip(aros, aros[1:])): M.tira(a, b, grupos[k])
    for k in range(n):
        M.cara((aros[0][(k+1) % n], aros[0][k], np.array([0, 0, perfil[0][1]])), None, "base")
        M.cara((aros[-1][k], aros[-1][(k+1) % n], np.array([0, 0, perfil[-1][1]])), None, "techo")


def valvula(mat):
    M = Malla(); rc, r, z0 = m("valvula_radio_collar"), m("valvula_radio_cuerpo"), m("valvula_borde_inferior_z")
    z2 = m("alto_vidrio_sin_tapa") - HOLGURA; z1 = z2 - 3*MM; t = m("tubo_diametro")/2
    revolucion(M, [(t*1.9, z0), (t*1.9, z0 + 3*MM), (r, z0 + 4.5*MM), (r, z1), (rc, z1), (rc, z2)], 32, ["a", "b", "c", "d", "e"])
    return M.objeto("valvula", mat)


def tubo(mat):
    p = np.array(crudo("tubo_recorrido"), float)*MM
    t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    q = np.linspace(0, t[-1], 25)
    x, z = forma.pchip(t, p[:, 0], q, 0), forma.pchip(t, p[:, 1], q)
    r, n = m("tubo_diametro")/2, 12
    dx, dz = np.gradient(x), np.gradient(z)
    M, aros = Malla(), []
    for a, b, u, w in zip(x, z, dx, dz):
        d = np.array([u, 0, w])/np.hypot(u, w); lado = np.array([d[2], 0, -d[0]])
        aros.append([np.array([a, 0, b]) + r*(np.cos(s)*lado + np.sin(s)*np.array([0, 1, 0])) for s in np.linspace(0, 2*np.pi, n, endpoint=False)])
    for a, b in zip(aros, aros[1:]): M.tira(a, b, "t")
    for ar, sg, c in ((aros[0], -1, (x[0], 0, z[0])), (aros[-1], 1, (x[-1], 0, z[-1]))):
        for k in range(n):
            tr = (ar[k], ar[(k+1) % n], np.array(c)); M.cara(tr if sg > 0 else tr[::-1], None, ("f", sg))
    return M.objeto("tubo", mat)


def gris(nombre, v, rug=.45):
    mt = bpy.data.materials.new("gris_" + nombre); mt.use_nodes = True
    b = mt.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (v, v, v, 1); b.inputs["Roughness"].default_value = rug
    return mt


def revisar(o):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    c = np.array([v.co[:] for v in bm.verts])/MM
    vol = bm.calc_volume(signed=True)*1e6
    me.calc_loop_triangles()
    print("MEDIDA", o.name, "min", c.min(0).round(2), "max", c.max(0).round(2), "tris", len(me.loop_triangles),
          "| aristas abiertas", sum(not e.is_manifold for e in bm.edges), "giro mal", sum(not e.is_contiguous for e in bm.edges if e.is_manifold),
          "sueltos", sum(not v.link_faces for v in bm.verts), "volumen ml", round(vol, 1))
    t = BVHTree.FromBMesh(bm); bm.free(); return t


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
    v, cont = vidrio(gris("vidrio", .55)); t, lado, arriba = tapa(gris("tapa", .10, .3))
    va, tu = valvula(gris("valvula", .5)), tubo(gris("tubo", .7))
    print("CONTEO filas", len(cont), "por fila", cont, "| hoyuelos lado", lado, "arriba", arriba)
    T = {o.name: revisar(o) for o in (v, t, va, tu)}
    # capacidad y grosor minimo
    cap = 0; cs = cavidad()
    for (z0, a0, b0, n0), (z1, a1, b1, n1) in zip(cs, cs[1:]):
        th = np.linspace(0, 2*np.pi, 400); area = []
        for a, b, n in ((a0, b0, n0), (a1, b1, n1)):
            x, y = curva(th, a, b, n); area.append(abs(np.sum(x[:-1]*y[1:] - x[1:]*y[:-1]))/2)
        cap += sum(area)/2*(z0 - z1)
    print("CAPACIDAD ml", round(cap*1e6, 1))
    gmin = 9
    for z, a, b, n in cs[3:]:
        for th in np.linspace(0, 2*np.pi, 90):
            x, y = curva(np.array(th), a, b, n); o_ = Vector((float(x), float(y), z)); d = Vector((float(x)/a**2, float(y)/b**2, 0)).normalized()
            h = T["vidrio"].ray_cast(o_ + d*2e-4, d)
            if h[0]: gmin = min(gmin, (h[3] + 2e-4)/MM)
    print("GROSOR minimo mm", round(gmin, 2))
    for a, b in (("vidrio", "tapa"), ("vidrio", "valvula"), ("vidrio", "tubo"), ("tapa", "valvula")):
        print("CRUCE", a, b, len(T[a].overlap(T[b])))
    bpy.ops.wm.save_as_mainfile(filepath=str(RAIZ / "blender" / "envase_trabajo.blend"))


if __name__ == "__main__":
    main()
