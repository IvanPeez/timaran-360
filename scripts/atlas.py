"""Reparto de la textura final: 22 tiras (una por columna de puntas), el panel, el fondo y la cara de atras."""
import importlib.util
from pathlib import Path
import numpy as np
from comun import MM, m
AQUI = Path(__file__).resolve().parent
_e = importlib.util.spec_from_file_location("detalle", AQUI / "20_detalle.py")
D = importlib.util.module_from_spec(_e); _e.loader.exec_module(D)

LADO = 2048
BLANCO = .80                       # luz del fondo claro del horneado
ELEV = np.radians(18)              # se fotografia un poco desde arriba, como se mira un envase en la mesa
T_AN, T_AL, SEP = 186, 880, 3      # tamano de cada tira y margen, en pixeles
P_AN, P_AL = 640, 282              # panel


def _ejes(n):
    n = np.array([n[0], n[1], 0.])/np.hypot(n[0], n[1])
    f = -(n*np.cos(ELEV) + np.array([0, 0, 1])*np.sin(ELEV))
    r = np.array([-n[1], n[0], 0.])
    return r, np.cross(r, f), f


def vistas():
    """nombre -> ejes de camara, caja que cubre (m) y sitio en la textura (px, origen abajo a la izquierda)."""
    v = {}
    for j in range(D.NC):
        a = (D.COL[j] + D.SIG[j])/2
        n = D.normal(a, 40*MM); r, u, f = _ejes(n)
        zs = np.concatenate([np.linspace(0, m("alto_vidrio_sin_tapa"), 40)])
        P = [D.sup(t, max(z, 0)) + D.normal(t, max(z, D.FZ[0]))*h for z in zs for t in np.linspace(D.COL[j], D.SIG[j], 5) for h in (0, m("saliente_puntas"))]
        x, y = np.array(P) @ r, np.array(P) @ u; g = .3*MM
        v[f"c{j}"] = dict(r=r, u=u, f=f, caja=(x.min() - g, x.max() + g, y.min() - g, y.max() + g),
                          px=(T_AN - 2*SEP, T_AL - 2*SEP), en=((j % 11)*T_AN + SEP, (j//11)*T_AL + SEP))
    r, u, f = _ejes((0, -1)); X = D.CX[-1]
    P = np.array([(x, y, z) for x in (-X, X) for y in (-D.B, -D.B + 6*MM) for z in (D.FZ[4], D.FZ[7])])
    x, y = P @ r, P @ u
    v["panel"] = dict(r=r, u=u, f=f, caja=(x.min(), x.max(), y.min(), y.max()), px=(P_AN - 2*SEP, P_AL - 2*SEP), en=(SEP, 2*T_AL + SEP))
    return v


ATRAS = (P_AN + 20, 2*T_AL + SEP, 400, P_AL - 2*SEP)      # cara de atras vista por dentro: 4 tonos x altura
FONDO = (P_AN + 460, 2*T_AL + SEP, 200, P_AL - 2*SEP)      # piso interior


def ajustar(a, W, H):
    """Reduce la imagen al hueco promediando (interpolacion por areas)."""
    for eje, n in ((0, H), (1, W)):
        k = a.shape[eje]
        ac = np.concatenate([np.zeros_like(np.take(a, [0], eje)), np.cumsum(a, eje, dtype=np.float64)], eje)
        b = np.linspace(0, k, n + 1); i = np.minimum(b.astype(int), k - 1); t = b - i
        s = [1]*a.ndim; s[eje] = -1; t = t.reshape(s)
        q = np.take(ac, i, eje)*(1 - t) + np.take(ac, i + 1, eje)*t
        a = np.diff(q, axis=eje)/(k/n)
    return a


def uv(P, vista):
    x0, x1, y0, y1 = vista["caja"]; W, H = vista["px"]; a, b = vista["en"]
    P = np.asarray(P, float)
    x = np.clip((P @ vista["r"] - x0)/(x1 - x0), 0, 1); y = np.clip((P @ vista["u"] - y0)/(y1 - y0), 0, 1)
    return np.stack([(a + x*W)/LADO, (b + y*H)/LADO], -1)
