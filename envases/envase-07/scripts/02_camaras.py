"""Calcula a la vez la camara de cada foto y las medidas que no se midieron: alturas de las filas, saliente, fondo entre puntas y hombro.
Uso: blender -b --factory-startup --python envases/envase-07/scripts/02_camaras.py -- --envase envase-07 [--escribir]
--escribir guarda camaras.json. Las medidas se pasan a medidas.json a mano, tras revisarlas."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, crudo
W, H = 900, 1600
P = {k: v for k, v in json.loads((ENV/"camaras_puntos.json").read_text(encoding="utf-8")).items() if k != "nota"}
VISTA = {"-y": ((1, 0, 0), (0, 0, 1)), "+y": ((-1, 0, 0), (0, 0, 1)), "-x": ((0, -1, 0), (0, 0, 1)), "+x": ((0, 1, 0), (0, 0, 1)),
         "+z": ((1, 0, 0), (0, 1, 0)), "-z": ((-1, 0, 0), (0, 1, 0))}       # derecha y arriba de la imagen
ZT, ZB, R = crudo("alto_total_con_tapa"), crudo("alto_total_con_tapa") - crudo("tapa_alto"), crudo("tapa_diametro")/2
AM = crudo("ancho_maximo")/2
FILAS = ["h2", "h1", *map(str, range(1, 11))]
LIB = {"B": 18, "n": 2.3, "S": 2, "pie": 2, "ventana": 16, "ah2": 20.5, "ah1": 24.5, "bh2": 14.5, "bh1": 16.5, "A": AM, "R": R, "ZB": ZB}
LIB.update({"z" + f: z for f, z in zip(FILAS, [64, 60, 55, 49.5, 44, 38.5, 33, 27.5, 22, 16.5, 11, 5.5])})
FIJOS = ["A", "R", "ZB"]                                                     # medidas del usuario
CENTRO = 3.2                                                                 # las puntas delanteras mas cercanas al eje estan a media celda
T = np.linspace(0, 2*np.pi, 180, endpoint=False)


def ejes(p, v):
    r, u = np.array(VISTA[v], float); B = np.array([r, u, np.cross(u, r)])
    a, b, c = p[3:6]
    ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    return np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]) @ B


def proy(p, v, X):
    q = (np.atleast_2d(X) - p[:3]) @ ejes(p, v).T; k = p[6]*1000/q[:, 2]
    return np.column_stack([W/2 + k*q[:, 0], H/2 - k*q[:, 1]])


def ovalo(a, b, n, z):
    c, s = np.cos(T), np.sin(T); e = 2/n
    return np.column_stack([a*np.sign(c)*abs(c)**e, b*np.sign(s)*abs(s)**e, np.full(len(T), z)])


def al_contorno(q, pts):
    """Distancia con signo de cada punto al contorno convexo q."""
    d = np.column_stack([np.cos(T), np.sin(T)]); return (np.array(pts, float) @ d.T - (q @ d.T).max(0)).max(1)


def residuo(p, f, d):
    v = f["vista"]; out = []
    if v[1] != "z":
        r = np.array(VISTA[v][0], float); hacia = -np.cross(np.array(VISTA[v][1], float), r)   # hacia: de la camara al envase, cambiado de signo
        aro = lambda z: proy(p, v, ovalo(d["R"], d["R"], 2, z))
        q, k = aro(ZT), aro(d["ZB"]); cerca = (ovalo(1, 1, 2, 0) @ hacia).argmax()
        out += [q[:, 0].min() - f["tapa_sup"][0], q[:, 0].max() - f["tapa_sup"][1], q[:, 1].min() - f["tapa_sup"][2]]
        out += [k[:, 0].min() - f["tapa_inf"][0], k[:, 0].max() - f["tapa_inf"][1], k[cerca, 1] - f["tapa_inf"][2]]
        lado = v[1] == "x"
        for n, par in f["filas"].items():
            s = (d["b" + n] if lado else d["a" + n]) if n[0] == "h" else (d["B"] if lado else d["A"])
            for sg, u in zip((-1, 1), par):
                if u: out += list((proy(p, v, r*s*sg + hacia*(CENTRO if lado else 0) + [0, 0, d["z" + n]])[0] - u)*[1, .6])
        if "ventana" in f:
            i, x, _ = f["ventana"]; out.append(proy(p, v, [0, -d["ventana"], d["z3"]])[0, 0] - x)
        out += list(al_contorno(proy(p, v, ovalo(d["A"] - d["S"] - d["pie"], d["B"] - d["S"] - d["pie"], d["n"], 0)), f["pie"]))
    elif v == "+z":
        q = proy(p, v, ovalo(d["R"], d["R"], 2, ZT)); a = f["aro"]
        out += [q[:, 0].min() - a[0], q[:, 0].max() - a[1], q[:, 1].min() - a[2], q[:, 1].max() - a[3]]
        for sg, u in zip((-1, 1), f["lados"]): out += list(proy(p, v, [sg*d["A"], 0, d["z1"]])[0] - u)
    else:
        out += list(al_contorno(proy(p, v, ovalo(d["A"], d["B"], d["n"], d["z10"])), f["puntas"]))
        out += list((proy(p, v, [0, 0, d["ZB"]])[0] - f["cuello"])*.5)              # sin esto la inclinacion de la camara queda suelta
    return np.array([*out, (p[6] - 1.25)*20])


def inicio(v):
    f = np.cross(np.array(VISTA[v][1], float), np.array(VISTA[v][0], float)); dist = 230 if v[1] != "z" else 250
    return np.array([*(-f*dist + np.array([0, 0, 65 if v[1] != "z" else (60 if v == "+z" else 0)])), 0, 0, 0, 1.25])


def lm(fun, x, esc, n):
    lam, r = 1e-2, fun(x)
    for _ in range(n):
        J = np.column_stack([(fun(x + e*1e-3) - r)/1e-3 for e in np.diag(esc)])
        while lam < 1e9:
            G = J.T @ J; y = x + esc*np.linalg.solve(G + lam*np.diag(np.diag(G) + 1e-9), -J.T @ r); ry = fun(y)
            if np.isfinite(ry).all() and ry @ ry < r @ r: break
            lam *= 4
        else: break
        mejora = r @ r - ry @ ry; x, r, lam = y, ry, lam*.3
        if mejora < 1e-4*(r @ r): break
    return x, r


ECAM = np.array([1, 1, 1, .01, .01, .01, .01]); N = list(P)


def ajustar(fijos, cambios={}):
    d0 = {**LIB, **cambios}; K = [k for k in LIB if k not in fijos]
    cams = [lm(lambda p: residuo(p, P[k], d0), inicio(P[k]["vista"]), ECAM, 40)[0] for k in N]
    x0 = np.array([d0[k] for k in K]); s = np.array([.5 if k == "n" else 4 for k in K])
    dd = lambda t: {**d0, **dict(zip(K, t[7*len(N):]))}
    foc = lambda t: t[6:7*len(N):7]                                          # mismo telefono: la focal casi no cambia de una foto a otra
    f = lambda t: np.concatenate([residuo(t[7*i:7*i+7], P[k], dd(t)) for i, k in enumerate(N)] + [(t[7*len(N):] - x0)/s, (foc(t) - foc(t).mean())*150])
    t, r = lm(f, np.concatenate([*cams, x0]), np.concatenate([np.tile(ECAM, len(N)), np.full(len(K), .3)]), 40)
    return t, dd(t), r


t, d, r = ajustar(FIJOS); sal = {}
for i, k in enumerate(N):
    p = t[7*i:7*i+7]; e = ejes(p, P[k]["vista"]); q = residuo(p, P[k], d)
    sal[k] = {"foto": P[k]["foto"], "pos_mm": list(p[:3]), "derecha": list(e[0]), "arriba": list(e[1]), "frente": list(e[2]), "focal_px": p[6]*1000}
    print("CAMARA", k, "pos", p[:3].round(), "focal", round(p[6]*1000), "error medio px", np.abs(q).mean().round(2), "max", np.abs(q).max().round(1))
print("COSTE", round(float(r @ r), 1)); print("ESTIMADO", {k: round(float(v), 2) for k, v in d.items()})
print("FONDO entre puntas", round(2*d["B"], 1), "| en la ventana", round(d["B"] + d["ventana"], 1))
if "--escribir" in sys.argv: (ENV/"camaras.json").write_text(json.dumps(sal, indent=1), encoding="utf-8")
if "--contraste" in sys.argv:                                               # que preferirian las fotos si se suelta una medida
    for k in sys.argv[sys.argv.index("--contraste") + 1].split(","):
        if k == "B": _, e, q = ajustar(FIJOS + ["B"], {"B": 17.5}); print("CONTRASTE fondo entre puntas fijo en 35: coste", round(float(q @ q), 1)); continue
        _, e, q = ajustar([x for x in FIJOS if x not in k.split("+")]); print("CONTRASTE sueltos", k, {x: round(float(e[x]), 2) for x in ("A", "B", "R", "ZB", "S", "ventana", "n")}, "coste", round(float(q @ q), 1))
