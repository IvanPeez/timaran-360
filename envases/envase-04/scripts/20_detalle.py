"""Fase 3 del cintura: vidrio completo con rosca, puntitos y rebaje en la base, y hueco de piso arqueado. Una sola pieza: no lleva tapa, valvula ni tubo.
Uso: blender -b --factory-startup --python envases/envase-04/scripts/20_detalle.py -- --envase envase-04"""
import sys
from pathlib import Path
import bpy, bmesh
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, MM, crudo
import vidrio as R, silueta as si
F, D, H, T = R.F, R.D, R.H, R.T
LADOS, PASO_Z, AROS = 192, .1, 14                              # densidad de malla (no son medidas): vueltas del cuello, paso en altura (mm) y aros de los fondos


def fondo(aro, sube, borde=1.):
    """Aros que cierran una seccion hacia su centro. Pasan de la planta rectangular a un ovalo y suben 'sube' mm con transicion suave desde 'borde'."""
    p, z = aro[:, :2], aro[0, 2]; a, b = abs(p).max(0); e = p/(((abs(p[:, :1])/a)**4 + (abs(p[:, 1:])/b)**4)**.25); out = []
    for t in np.cos(np.linspace(0, np.pi/2, AROS + 1))[1:-1]:
        w = np.clip((1 - t)/.12, 0, 1); s = np.clip((borde - t)/(borde if borde == 1 else borde*.18), 0, 1); out.append(np.column_stack([t*(p*(1 - w) + e*w), np.full(len(p), z + sube*s*s*(3 - 2*s))]))
    return out[::-1]


def cavidad():
    """Hueco de la fase 2 con el piso y el techo arqueados a todo lo ancho."""
    b, sube, cb = crudo("pared_base"), crudo("cavidad_sube"), crudo("cavidad_radios")[2]; alta, ca, r = crudo("detalle_hueco"); piso, techo, tramo = crudo("cavidad_arcos")
    d = {**D, "esquina_radio": r, "canto_alto_radio": ca, "canto_bajo_radio": cb, "hombro_sube": sube, "boquilla_alto": 0, "alto_total": si.borde(D) - alta - b + sube, "boquilla_diametro": 2*crudo("boca_radio") + 2}
    for k in ("ancho", "fondo"): d["base_" + k], d[k + "_cuarto"], d[k + "_medio"], d[k] = crudo("cavidad_" + k)
    a = [*si.lados(d, F.ESQUINA, F.CARA, F.CANTO, F.TRAMOS), *si.hombro(d, F.ESQUINA, F.CARA, F.HOMBRO)]; a = fondo(a[0], 0) + a; n = len(si.lados(d, F.ESQUINA, F.CARA, F.CANTO, F.TRAMOS)) + AROS - 1; top = si.borde(d); out = []
    for i, x in enumerate(a):
        x = x.copy(); z = x[:, 2]; arco = 1 - np.clip(abs(x[:, 0])/(crudo("cavidad_ancho")[0]/2 if z[0] < top/2 else crudo("cavidad_ancho")[3]/2), 0, 1)**2
        s = np.clip((z - (top - tramo))/tramo, 0, 1) if i < n else 1 - np.clip((z - top)/sube, 0, 1)                 # el techo pierde la curva al llegar a la boca
        x[:, 2] = z + b + arco*(piso*np.clip(1 - z/tramo, 0, 1) + techo*s); out.append(x)
    return F.objeto("cavidad", *F.anillos(out), .55)


def cuello(lados=LADOS, paso=PASO_Z):
    """Cuello con la rosca como relieve: en cada punto, lo que sobresalga mas entre las vueltas y el anillo."""
    r0, rb, b = D["boquilla_diametro"]/2, crudo("cuello_base_radio"), crudo("boquilla_bisel"); P = np.array(crudo("rosca_recorrido"), float); h, w, fin = crudo("rosca_perfil"); za = crudo("anillo_z"); pie, alto = crudo("cuello_pie")
    g = np.linspace(0, 360, lados, endpoint=False); q = np.linspace(0, np.pi/2, 5)
    z = np.concatenate([np.arange(H - 2, T - b, paso), T - b + b*np.sin(q)]); base = np.concatenate([np.full(len(z) - 5, r0), r0 - b + b*np.cos(q)]); s = np.clip((z - (za - w))/w, 0, 1); base = np.where(z < za, rb + (r0 - rb)*s*s*(3 - 2*s), base)
    base = base + pie*np.clip(1 - (z - H)/alto, 0, 1)**2*(z >= H)                 # se abre al llegar al hombro
    base = np.where(z < H, r0 - .5, base)
    k = np.arange(P[0, 0], P[-1, 0] + 1, 2.); alt = np.interp(k, P[:, 0], P[:, 1]); n = 31; alt = np.convolve(np.pad(alt, n//2, "reflect", reflect_type="odd"), np.ones(n)/n, "valid")
    lomo = lambda x: h*np.clip(1 - (x/w)**2, 0, 1)**1.5; sale = np.tile(lomo(z - za)[:, None], (1, lados))
    for v in range(0, int(P[-1, 0]//360) + 1):
        t = g + 360*v; ok = (t >= P[0, 0]) & (t <= P[-1, 0]); f = np.clip(np.minimum(t - P[0, 0], P[-1, 0] - t)/fin, 0, 1)**.5*ok; sale = np.maximum(sale, lomo(z[:, None] - np.interp(t, k, alt))*f)
    a = np.radians(g); R_ = base[:, None] + sale; return F.objeto("cuello", *F.anillos([np.column_stack([r*np.cos(a), r*np.sin(a), np.full(lados, zz)]) for r, zz in zip(R_, z)]), .55)


def puntitos(n=4):
    """Relieve de la base: el envase se apoya en el. Cuerpos redondeados que bajan hasta Z = 0. n: puntos por esquina."""
    a, l, h = crudo("puntitos_forma"); X, Y = D["base_ancho"]/2, D["base_fondo"]/2; V, C = [], []; lista = []
    k, p, m = crudo("puntitos_largos"); lista += [(x, s*(Y - m), a, l) for x in (np.arange(k) - (k - 1)/2)*p for s in (-1, 1)]
    k, p, m = crudo("puntitos_cortos"); lista += [(s*(X - m), y, l, a) for y in (np.arange(k) - (k - 1)/2)*p for s in (-1, 1)]
    c, mx, my = crudo("puntitos_esquina"); lista += [(s*(X - mx), t*(Y - my), c, c) for s in (-1, 1) for t in (-1, 1)]
    for x, y, lx, ly in lista:
        aros = []
        for z, e in ((0, .45), (h*.12, .27), (h*.4, .1), (h, 0), (h + .3, 0)):      # e: cuanto se mete el borde
            ux, uy = lx/2 - e, ly/2 - e; r = min(ux, uy)*.9 if lx != ly else .4; g = np.concatenate([np.linspace(0, np.pi/2, n) + i*np.pi/2 for i in range(4)]); q = np.repeat([[1, 1], [-1, 1], [-1, -1], [1, -1]], n, 0)
            aros.append(np.column_stack([x + q[:, 0]*(ux - r) + r*np.cos(g), y + q[:, 1]*(uy - r) + r*np.sin(g), np.full(4*n, z)]))
        v, c_ = F.anillos(aros); C += [tuple(i + len(V) for i in f) for f in c_]; V += v
    return F.objeto("puntitos", V, C, .55)


def exterior(vueltas=LADOS, paso=PASO_Z):
    h = crudo("puntitos_forma")[2]; d = {**D, "alto_total": T - h}; borde, hondo = crudo("huella")
    a = [*si.lados(d, F.ESQUINA, F.CARA, F.CANTO, F.TRAMOS), *si.hombro(d, F.ESQUINA, F.CARA, F.HOMBRO)]; o = F.objeto("vidrio", *F.anillos([x + [0, 0, h] for x in fondo(a[0], hondo, borde) + a]), .55)
    F.boole(o, cuello(vueltas, paso), "UNION"); F.boole(o, puntitos(), "UNION"); return o


def vidrio():
    o, k = exterior(), cavidad(); c0 = R.volumen(k)[0]; F.boole(k, R.boca(si.borde(D) - crudo("detalle_hueco")[0] - 3), "UNION"); c1 = R.volumen(k)[0] - np.pi*(crudo("boca_radio") + crudo("boquilla_bisel"))**2/1000
    F.boole(o, k, "DIFFERENCE"); o.name = o.data.name = "vidrio"; return o, c0, c1


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
    o, c0, c1 = vidrio(); me = o.data; bm = bmesh.new(); bm.from_mesh(me); v = np.array([p.co[:] for p in me.vertices])/MM; me.calc_loop_triangles()
    print("CAPACIDAD ml hasta el hombro", round(c0, 1), "hasta el borde", round(c1, 1), "dato", crudo("capacidad_ml"))
    print("MEDIDA min", v.min(0).round(2), "max", v.max(0).round(2), "tris", len(me.loop_triangles), "abiertas", sum(not e.is_manifold for e in bm.edges), "giro mal", sum(e.is_manifold and not e.is_contiguous for e in bm.edges), "vidrio ml", round(bm.calc_volume(signed=True)*1e6, 1)); vivos = set(bm.verts); piezas = 0
    while vivos:                                                                   # piezas sueltas: tiene que haber una sola
        cola = [vivos.pop()]; piezas += 1
        while cola:
            for e in cola.pop().link_edges:
                for x in e.verts:
                    if x in vivos: vivos.remove(x); cola.append(x)
    print("PIEZAS", piezas); bm.free(); bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend"))


if __name__ == "__main__": main()
