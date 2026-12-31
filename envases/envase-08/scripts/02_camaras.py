"""Camara de cada foto y medidas estimadas del Ibiza. En la foto de frente la tapa esta en la mesa, al lado del envase: su sitio tambien se calcula.
Uso: blender -b --factory-startup --python envases/envase-08/scripts/02_camaras.py -- --envase envase-08 [--escribir] [--libres clave,clave]
--libres deja que las fotos opinen tambien sobre medidas del usuario (solo para contrastar)."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, _D
import redondo as R

W, H = 900, 1600
P = {k: v for k, v in json.loads((ENV/"camaras_puntos.json").read_text(encoding="utf-8")).items() if k != "nota"}; N = list(P); D0 = R.numeros()
VISTA = {"-y": ((1, 0, 0), (0, 0, 1)), "+z": ((1, 0, 0), (0, 1, 0))}
LIBRES = ["base_curva_alto", "apoyo_z", "cuello_diametro", "anillo_z", "anillo_diametro", "rosca_diametro", "rosca_alto", "banda_alto", "banda_diametro", "boton_diametro"]
EXTRA = sys.argv[sys.argv.index("--libres") + 1].split(",") if "--libres" in sys.argv else []
AN = np.linspace(0, 2*np.pi, 72, endpoint=False); ARO = np.column_stack([np.cos(AN), np.sin(AN)])
ECAM = np.array([1, 1, 1, .01, .01, .01, .01]); M = 7*len(N)


def ejes(p, v):
    r, u = np.array(VISTA[v], float); B = np.array([r, u, np.cross(u, r)]); a, b, c = p[3:6]
    ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    return np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]) @ B


def proy(p, v, X): q = (X - p[:3]) @ ejes(p, v).T; k = p[6]*1000/q[:, 2]; return np.column_stack([W/2 + k*q[:, 0], H/2 - k*q[:, 1]])


def nubes(d, sitio):
    X = {n: np.concatenate([np.column_stack([r*ARO, np.full(len(ARO), z)]) for r, z in q]) for n, q in R.si.convexas(d).items()}
    X["tapa"] = X["tapa"] + np.array([*sitio, 0]); return X


def residuo(p, f, X):
    """Distancia con signo de cada punto leido al contorno de su parte. El ultimo valor ancla lo que un cuerpo redondo no define: que la camara mire desde -Y."""
    return np.concatenate([(np.array(f[n], float) @ ARO.T - (proy(p, f["vista"], x) @ ARO.T).max(0)).max(1) for n, x in X.items() if n in f] + [[p[0]*.05 if f["vista"] == "-y" else p[5]*20]])


def lm(f, x, e, n):
    r, l = f(x), 1e-2
    for _ in range(n):
        J = np.column_stack([(f(x + e*1e-3*(np.arange(len(x)) == i)) - r)/1e-3 for i in range(len(x))]); A, g = J.T @ J, J.T @ r; antes = r @ r
        for _ in range(12):
            y = x - e*np.linalg.solve(A + l*np.diag(np.diag(A) + 1e-9), g); q = f(y)
            if np.isfinite(q).all() and q @ q < antes: x, r, l = y, q, l*.3; break
            l *= 5
        if antes - r @ r < 1e-7*antes: break
    return x, r


# Arranque aproximado, solo para que el calculo converja: distancia y desvio de cada camara, y sitio de la tapa junto al envase.
INI = {"frente": [0, -330, 120, .25, -.15, 0, 1.2], "valvula": [0, -260, 190, 0, -.2, 0, 1.2], "arriba": [0, 0, 480, 0, 0, 0, 1.2]}
SITIO = [-75, 0]


def orden(d):
    """El escalon va debajo de la ranura y esta debajo del aro: se castiga lo que rompa ese orden."""
    return np.minimum([d["anillo_z"] - d["apoyo_z"] - 1.5, d["alto_hombro"] - d["anillo_z"] - 2.5], 0)*20


def ajustar(libres, x0):
    k0 = np.array([D0[k] for k in libres]); esc = np.array([.02 if "exponente" in k else .1 for k in libres])
    mezcla = lambda x: {**D0, **dict(zip(libres, map(float, x)))}
    def f(t):
        X = nubes(mezcla(t[M+2:]), t[M:M+2]); return np.concatenate([residuo(t[7*i:7*i+7], P[k], X) for i, k in enumerate(N)] + [(t[M+2:] - k0)*.05, orden(mezcla(t[M+2:]))])
    t, r = lm(f, np.concatenate([x0, k0]), np.concatenate([np.tile(ECAM, len(N)), [1, 1], esc]), 60); return t, mezcla(t[M+2:]), r


x0, _, r = ajustar([], np.concatenate([*(INI[k] for k in N), SITIO])); print("ARRANQUE coste", round(float(r @ r), 1))
t, d, r = ajustar(LIBRES + EXTRA, x0); X = nubes(d, t[M:M+2]); sal = {}
for i, k in enumerate(N):
    p = t[7*i:7*i+7]; e = ejes(p, P[k]["vista"]); q = residuo(p, P[k], X)[:-1]; j = 0
    sal[k] = {"foto": P[k]["foto"], "pos_mm": list(p[:3]), "derecha": list(e[0]), "arriba": list(e[1]), "frente": list(e[2]), "focal_px": p[6]*1000}
    if "tapa" in P[k]: sal[k]["tapa_en_mesa_mm"] = list(t[M:M+2])
    else: sal[k]["sin_tapa"] = True
    print("CAMARA", k, "pos", p[:3].round(), "focal", round(p[6]*1000), "error medio px", np.abs(q).mean().round(2), "max", np.abs(q).max().round(1))
    for n in X:
        if n in P[k]: print("  ", n, q[j:j+len(P[k][n])].round(1).tolist()); j += len(P[k][n])
print("COSTE", round(float(r @ r), 1), "ESTIMADO", {k: round(d[k], 2) for k in LIBRES + EXTRA})
if "--escribir" in sys.argv and not EXTRA:
    (ENV/"camaras.json").write_text(json.dumps(sal, indent=1), encoding="utf-8")
    for k in LIBRES: _D[k]["valor"] = round(d[k], 2)
    (ENV/"medidas.json").write_text("{\n" + ",\n".join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in _D.items()) + "\n}\n", encoding="utf-8"); print("OK escrito")
