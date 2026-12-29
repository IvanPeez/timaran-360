"""Calcula a la vez la camara de cada foto y las medidas estimadas del vidrio, dejando fijas las del usuario.
Uso: blender -b --factory-startup --python envases/envase-03/scripts/02_camaras.py -- --envase envase-03 [--escribir] [--contraste]
--escribir guarda camaras.json y actualiza en medidas.json lo estimado. --contraste: que valores preferirian las fotos para las medidas del usuario."""
import json, sys
from pathlib import Path
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, _D, crudo
import silueta as si

W, H, LENTE = 900, 1600, 1.3                               # foto (px) y lente comun del celular (miles de px)
P = {k: v for k, v in json.loads((ENV/"camaras_puntos.json").read_text(encoding="utf-8")).items() if k != "nota"}; N = list(P)
VISTA = {"-y": ((1, 0, 0), (0, 0, 1)), "+y": ((-1, 0, 0), (0, 0, 1)), "-x": ((0, -1, 0), (0, 0, 1)), "+x": ((0, 1, 0), (0, 0, 1)),
         "+z": ((1, 0, 0), (0, 1, 0)), "+z180": ((-1, 0, 0), (0, -1, 0)), "-z": ((-1, 0, 0), (0, 1, 0))}       # derecha y arriba de la imagen
USUARIO = ("alto_total", "boquilla_alto", "boquilla_diametro"); D0 = {k: float(crudo(k)) for k in si.CLAVES + USUARIO}
LIBRES = [k for k in si.CLAVES if not (_D[k]["confirmado"] or _D[k].get("fijo"))]
AN = np.linspace(0, 2*np.pi, 120, endpoint=False); ARO = np.column_stack([np.cos(AN), np.sin(AN)])


def ejes(p, v):
    r, u = np.array(VISTA[v], float); B = np.array([r, u, np.cross(u, r)])      # filas: derecha, arriba, frente
    a, b, c = p[3:6]; ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    return np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]) @ B


def proy(p, v, X):
    q = (X - p[:3]) @ ejes(p, v).T; k = p[6]*1000/q[:, 2]; return np.column_stack([W/2 + k*q[:, 0], H/2 - k*q[:, 1]])


def malla(d): return np.concatenate([np.column_stack([s := si.seccion(z, d), np.full(len(s), z)]) for z in si.alturas(d)])


def residuo(p, f, d, X):
    v = f["vista"]; q = proy(p, v, X); out = list((np.array(f["cuerpo"], float) @ ARO.T - (q @ ARO.T).max(0)).max(1))   # distancia con signo al contorno convexo
    aro = lambda z: proy(p, v, np.column_stack([ARO*d["boquilla_diametro"]/2, np.full(len(ARO), z)])); T = d["alto_total"]
    if "cuello" in f: a, (l, r, t) = aro(T - 2), f["cuello"]; out += [a[:, 0].min() - l, a[:, 0].max() - r, aro(T)[:, 1].min() - t]
    if "aro" in f: a, (x, y, r) = aro(T), f["aro"]; c = (a.max(0) + a.min(0))/2; out += [c[0] - x, c[1] - y, np.ptp(a[:, 0])/2 - r]
    return np.array(out + [(p[6] - LENTE)*100])


def inicio(v): r, u = np.array(VISTA[v], float); return np.array([*(np.array([0, 0, 50]) - np.cross(u, r)*260), 0, 0, 0, LENTE])


def lm(f, x, e, n):
    """Levenberg-Marquardt con derivadas numericas. e: escala de cada variable."""
    r, l = f(x), 1e-2
    for _ in range(n):
        J = np.column_stack([(f(x + e*1e-3*(np.arange(len(x)) == i)) - r)/1e-3 for i in range(len(x))]); A, g = J.T @ J, J.T @ r; antes = r @ r
        for _ in range(8):
            y = x - e*np.linalg.solve(A + l*np.diag(np.diag(A) + 1e-9), g); q = f(y)
            if q @ q < antes: x, r, l = y, q, l*.3; break
            l *= 5
        if antes - r @ r < 1e-4*antes: break
    return x, r


ECAM = np.array([1, 1, 1, .01, .01, .01, .01])


def ajustar(libres, n=60):
    X = malla(D0); cams = [lm(lambda p: residuo(p, P[k], D0, X), inicio(P[k]["vista"]), ECAM, 80)[0] for k in N]; x0 = np.array([D0[k] for k in libres]); s0 = np.maximum(abs(x0)*.12, 1.)
    lim = lambda x: {**D0, **{k: max(float(v), .3) for k, v in zip(libres, x)}}

    def f(t): d = lim(t[7*len(N):]); X = malla(d); return np.concatenate([residuo(t[7*i:7*i+7], P[k], d, X) for i, k in enumerate(N)] + [(t[7*len(N):] - x0)/s0*.5])
    t, r = lm(f, np.concatenate([*cams, x0]), np.concatenate([np.tile(ECAM, len(N)), np.maximum(abs(x0)*.02, .05)]), n); return t, lim(t[7*len(N):]), r


t, d, r = ajustar(LIBRES); X = malla(d); sal = {}
for i, k in enumerate(N):
    p = t[7*i:7*i+7]; e = ejes(p, P[k]["vista"]); q = residuo(p, P[k], d, X)
    sal[k] = {"foto": P[k]["foto"], "pos_mm": list(p[:3]), "derecha": list(e[0]), "arriba": list(e[1]), "frente": list(e[2]), "focal_px": p[6]*1000}
    print("CAMARA", k, "pos", p[:3].round(), "focal", round(p[6]*1000), "error medio px", np.abs(q).mean().round(2), "max", np.abs(q).max().round(1), "cuello", q[len(P[k]["cuerpo"]):-1].round(1))
print("COSTE", round(float(r @ r), 1)); print("ESTIMADO", {k: round(d[k], 2) for k in LIBRES})
if "--contraste" in sys.argv:
    for k in ("ancho", "fondo", "boquilla_alto", "boquilla_diametro"): _, e, q = ajustar(LIBRES + [k]); print("CONTRASTE", k, round(e[k], 1), "coste", round(float(q @ q), 1))
if "--escribir" in sys.argv:
    (ENV/"camaras.json").write_text(json.dumps(sal, indent=1), encoding="utf-8")
    for k in LIBRES: _D[k]["valor"] = round(d[k], 2)
    (ENV/"medidas.json").write_text("{\n" + ",\n".join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in _D.items()) + "\n}\n", encoding="utf-8"); print("OK escrito")
