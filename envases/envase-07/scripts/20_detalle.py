"""Fase 3: puntas, ventana, base gruesa, hoyuelos, valvula y tubo. Usa el generador de Vale de 100 ml y cambia lo propio de este envase.
Uso: blender -b --factory-startup --python envases/envase-07/scripts/20_detalle.py -- --envase envase-07"""
import sys, types
from pathlib import Path
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "comun"))
import comun
comun.RAIZ = comun.ENV                        # lee y guarda en la carpeta de este envase
from comun import MM, m, crudo
VALE = AQUI.parents[2] / "scripts" / "20_detalle.py"
FILA_V, FILAS_V, FILAS_P = 6, 3, 10           # primera fila de la ventana, filas que ocupa y filas de piramides
CAMBIOS = {                                   # texto del generador de Vale -> texto para este envase
    "if j < 8 and 4 <= i < 7: continue": f"if j < 6 and {FILA_V} <= i < {FILA_V + FILAS_V}: continue",
    "if i < 9: celda": f"if i < {FILAS_P}: celda",
    "elif i == 9: celda": f"elif i == {FILAS_P}: celda",
    "(alto - max(flecha - .1*MM, 0))": "alto",                      # en la foto de la base todas las puntas salen lo mismo
    "- 2*bis - paso*nf)/2": "- 2*bis - paso*nf)/2 + m('hoyuelo_desfase_z')",
    "(r*MM*np.cos(-np.pi/2 + 2*np.pi*k/n), r*MM*np.sin(-np.pi/2 + 2*np.pi*k/n))": "(r*MM*np.cos(np.pi/2 + 2*np.pi*k/n), r*MM*np.sin(np.pi/2 + 2*np.pi*k/n))",   # los anillos empiezan atras
}
codigo = VALE.read_text(encoding="utf-8")
for a, b in CAMBIOS.items():
    assert codigo.count(a) == 1, f"cambio el generador de Vale: no esta {a}"
    codigo = codigo.replace(a, b)
V = types.ModuleType("detalle_vale"); V.__file__ = str(VALE)
exec(compile(codigo, str(VALE), "exec"), V.__dict__)
sup, normal, FZ, W, PARTES = V.sup, V.normal, V.FZ, V.W, V.PARTES
assert abs(FZ[FILA_V] - m("panel_borde_inferior_z")) < 1e-9 and abs(FZ[FILA_V + FILAS_V] - FZ[FILA_V] - m("panel_frontal_alto")) < 1e-9, "las filas no calzan con la ventana"

# columna central del lateral, medida en las fotos (Vale reparte los tres tercios iguales)
_t = np.linspace(0, np.pi/2, 4001); _x, _y = V.curva(_t, V.A, V.B, V.N); _s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_x), np.diff(_y)))])
lat = float(np.interp(m("puntas_lateral_arco"), _s, _t)); V.COL[[7, 8, 16, 17]] = -lat, lat, np.pi - lat, np.pi + lat
V.SIG = np.append(V.COL[1:], V.COL[0] + 2*np.pi); COL, SIG = V.COL, V.SIG
assert V.NC == crudo("puntas_columnas") and len(FZ) == FILAS_P + 3 and (np.diff(COL) > 0).all()


def corte(j, i):
    """Piramide de la columna j cortada por la ventana: puntos de su base P(u, v), con u = 0 en la ventana, y los dos extremos del canto."""
    dentro, fuera = (COL[j] + SIG[j])/2, COL[j] if j == 0 else SIG[j]
    ang, z0, dz = (lambda u: dentro + (fuera - dentro)*u), FZ[i], FZ[i+1] - FZ[i]; zc = z0 + dz/2
    alto = lambda u: m("saliente_puntas")*(1 - u)
    canto = lambda u, z: sup(ang(u), z) + normal(ang(u), zc)*alto(u)
    q = np.linspace(0, .9, 400); u = float(q[np.argmin([abs(abs(canto(k, zc)[0]) - m("panel_frontal_ancho")/2) for k in q])])   # el ancho medido va de canto a canto
    h = crudo("ventana_corte_meseta")*dz/2; c0, c1 = canto(u, zc - h), canto(u, zc + h)
    return (lambda k, v: sup(ang(k), z0 + dz*v)), c0, c1, normal(ang(.5), zc)


def media(M, j, i):
    """Mitad de afuera de una piramide cortada por el borde de la ventana."""
    P, c0, c1, hacia = corte(j, i); us, vs = (0, 1 - 2*W, 1), (*PARTES, 1)
    def plana(tris):
        n = sum(np.cross(b - a, c - a) for a, b, c in tris)
        if n @ hacia < 0: tris, n = [t[::-1] for t in tris], -n
        n = n/np.linalg.norm(n)
        for t in tris: M.cara(t, (n, n, n))
    for v, c in ((0, c0), (1, c1)): e = [P(k, v) for k in us]; plana([(a, b, c) for a, b in zip(e, e[1:])])
    for k in (0, 1): e = [P(k, v) for v in vs]; plana([(e[0], e[1], c0), (e[1], e[2], c0), (e[2], c1, c0), (e[2], e[3], c1), (e[3], e[4], c1)])


def ventana(M):
    """Cara lisa que sigue la curva del vidrio, entre las mitades de la primera y la ultima columna."""
    an = [COL[j] + (SIG[j] - COL[j])*u for j in range(6) for u in PARTES][2:-1]
    zs = [FZ[i] + (FZ[i+1] - FZ[i])*v for i in range(FILA_V, FILA_V + FILAS_V) for v in PARTES] + [FZ[FILA_V + FILAS_V]]
    G = [[sup(a, z) for z in zs] for a in an]
    for a in range(len(an) - 1):
        for b in range(len(zs) - 1): M.cara((G[a][b], G[a+1][b], G[a+1][b+1], G[a][b+1]), None, "panel")
    for i in range(FILA_V, FILA_V + FILAS_V): media(M, 0, i); media(M, 5, i)


V.panel, V.corte = ventana, corte
if __name__ == "__main__": V.main()
