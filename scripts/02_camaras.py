"""Calcula la camara de cada foto por minimos cuadrados y la guarda en scripts/camaras.json.
Uso: blender -b --factory-startup --python scripts/02_camaras.py"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import RAIZ, crudo

W, H = 900, 1600
R, ZT = crudo("tapa_diametro")/2, crudo("alto_total_con_tapa")
ZB, S = ZT - crudo("tapa_alto"), crudo("saliente_puntas")
AM, BM = crudo("ancho_maximo")/2, crudo("fondo_maximo")/2
N = crudo("exponente_planta")
PIE = crudo("base_radio_canto") * .5


def ejes(p):
    """p: posicion(3), punto mirado(3 -> 2 angulos), giro, focal."""
    cy, sy, cp, sp = np.cos(p[3]), np.sin(p[3]), np.cos(p[4]), np.sin(p[4])
    f = np.array([cp*cy, cp*sy, sp])
    r = np.array([sy, -cy, 0.])
    u = np.cross(r, f)
    c, s = np.cos(p[5]), np.sin(p[5])
    return c*r + s*u, -s*r + c*u, f


def proy(p, X):
    r, u, f = ejes(p)
    d = np.asarray(X, float) - p[:3]
    k = p[6] * 1000 / (d @ f)
    return np.column_stack([W/2 + k*(d @ r), H/2 - k*(d @ u)])


def residuo(p, d):
    v = np.array(d["vista"], float)
    out = []
    if "circulo" in d:
        q = proy(p, [[-R, 0, ZT], [R, 0, ZT], [0, R, ZT], [0, -R, ZT]])
        out += list((q - d["circulo"]).ravel())
        zz = 54
        out += [proy(p, [[-AM, 0, zz]])[0, 0] - d["max"][0], proy(p, [[AM, 0, zz]])[0, 0] - d["max"][1]]
        out += [proy(p, [[0, BM, zz]])[0, 1] - d["max_y"][0], proy(p, [[0, -BM, zz]])[0, 1] - d["max_y"][1]]
    else:
        lat = np.array([-v[1], v[0], 0])                       # derecha de la imagen
        frente = abs(v[1]) > .5
        a, b = (AM, BM) if frente else (BM, AM)
        g = np.array([v[0], v[1], 0])
        z = lambda t: np.array([0, 0, t])
        t = np.linspace(0, 2*np.pi, 181)
        aro = R*(np.cos(t)[:, None]*lat + np.sin(t)[:, None]*g)
        for zz, k in ((ZT, "tapa_sup"), (ZB, "tapa_inf")):
            q = proy(p, aro + z(zz))
            i, j = q[:, 0].argmin(), q[:, 0].argmax()
            out += list((q[[i, j]] - d[k]).ravel())
            out.append(q[:, 1].min() - d["sup_centro"] if k == "tapa_sup" else q[45, 1] - d["inf_centro"])
        e = 2/N
        cc, ss = np.cos(t), np.sin(t)
        pie = ((AM - S - PIE)*(np.sign(cc)*abs(cc)**e)[:, None]*[1, 0, 0]
               + (BM - S - PIE)*(np.sign(ss)*abs(ss)**e)[:, None]*[0, 1, 0])
        q = proy(p, pie)
        out += [q[:, 0].min() - d["pie"][0], q[:, 0].max() - d["pie"][1], q[:, 1].max() - d["pie_y"]]
        q = proy(p, [-a*lat + z(50), a*lat + z(50)])[:, 0]
        out += list(q - d["max"])
    out.append((p[6] - 1.25) * 8)                             # la focal parte de un telefono tipico
    return np.array(out)


def ajustar(d):
    v = np.array(d["vista"], float)
    arriba = "circulo" in d
    dist = 230.
    pos = np.array([v[0]*dist, v[1]*dist, 330.]) if arriba else np.array([v[0]*dist, v[1]*dist, 80.])
    if arriba: pos[1] = -20
    p = np.array([*pos, np.arctan2(-v[1], -v[0]), -1.5 if arriba else -.1, 0, 1.25])
    lam, r = 1e-2, residuo(p, d)
    esc = np.array([1, 1, 1, .01, .01, .01, .01])
    for _ in range(60):
        J = np.column_stack([(residuo(p + esc*1e-3*e, d) - r)/1e-3 for e in np.eye(7)])
        dp = np.linalg.solve(J.T@J + lam*np.diag(np.diag(J.T@J) + 1e-9), -J.T@r)
        q = p + esc*dp
        rq = residuo(q, d)
        if rq@rq < r@r: p, r, lam = q, rq, lam*.4
        else: lam *= 4
        if lam > 1e12: break
    return p, r


PUNTOS = json.loads((RAIZ/"scripts/camaras_puntos.json").read_text(encoding="utf-8"))
sal = {}
for n, d in PUNTOS.items():
    if n == "nota": continue
    p, r = ajustar(d)
    e = ejes(p)
    sal[n] = {"foto": d["foto"], "pos_mm": list(p[:3]), "derecha": list(e[0]), "arriba": list(e[1]), "frente": list(e[2]), "focal_px": p[6]*1000}
    print("CAMARA", n, "pos", p[:3].round(), "focal", round(p[6]*1000), "error px", r.round(1))
(RAIZ/"scripts/camaras.json").write_text(json.dumps(sal, indent=1), encoding="utf-8")

if "--contraste" in sys.argv:
    # Que dimensiones preferirian las fotos, dejando fijo solo el alto total.
    NOM = ["R", "ZB", "AM", "BM", "S"]
    def total(x):
        globals().update(dict(zip(NOM, x)))
        return sum(float(ajustar(d)[1] @ ajustar(d)[1]) for n, d in PUNTOS.items() if n not in ("nota", "arriba"))
    x = np.array([globals()[k] for k in NOM]); paso = np.array([.6, 1, 1.5, 1, .5]); c = total(x)
    print("CONTRASTE inicial", dict(zip(NOM, x)), round(c))
    for _ in range(14):
        mejora = False
        for i in range(5):
            for sg in (1, -1):
                y = x.copy(); y[i] += sg*paso[i]; cy = total(y)
                if cy < c: x, c, mejora = y, cy, True; break
        if not mejora: paso = paso/2
    print("CONTRASTE fotos  ", dict(zip(NOM, x.round(2))), round(c))
