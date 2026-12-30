"""Camara de cada foto y medidas estimadas de un envase redondo, dejando fijas las del usuario.
Uso: blender -b --factory-startup --python envases/comun/redondo_02_camaras.py -- --envase envase-05 [--escribir] [--contraste] [--libres clave,clave]
--escribir guarda camaras.json y las estimadas en medidas.json. --contraste: que valor preferirian las fotos para cada medida grande."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ENV, _D
import redondo as R

W, H, LENTE = 900, 1600, 1.3                                           # foto (px) y lente comun del celular (miles de px)
P = {k: v for k, v in json.loads((ENV/"camaras_puntos.json").read_text(encoding="utf-8")).items() if k != "nota"}; N = list(P); D0 = R.numeros()
VISTA = {"-y": ((1, 0, 0), (0, 0, 1)), "+z": ((1, 0, 0), (0, 1, 0)), "-z": ((-1, 0, 0), (0, 1, 0))}     # derecha y arriba de la imagen
LIBRES = sys.argv[sys.argv.index("--libres") + 1].split(",") if "--libres" in sys.argv else [k for k in getattr(R.si, "LIBRES", ())]
AN = np.linspace(0, 2*np.pi, 180, endpoint=False); ARO = np.column_stack([np.cos(AN), np.sin(AN)])
ECAM = np.array([1, 1, 1, .01, .01, .01, .01])


def ejes(p, v):
    r, u = np.array(VISTA[v], float); B = np.array([r, u, np.cross(u, r)]); a, b, c = p[3:6]     # filas: derecha, arriba, frente
    ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    return np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]) @ B


def proy(p, v, X): q = (X - p[:3]) @ ejes(p, v).T; k = p[6]*1000/q[:, 2]; return np.column_stack([W/2 + k*q[:, 0], H/2 - k*q[:, 1]])


def nubes(d): return {n: np.concatenate([np.column_stack([r*ARO, np.full(len(ARO), z)]) for r, z in q]) for n, q in R.si.convexas(d).items()}


def residuo(p, f, X):
    """Distancia con signo de cada punto leido al contorno de su parte, y un ancla suave para lo que un cuerpo redondo no define."""
    out = [(np.array(f[n], float) @ ARO.T - (proy(p, f["vista"], x) @ ARO.T).max(0)).max(1) for n, x in X.items() if n in f]
    return np.concatenate([*out, [(p[6] - LENTE)*50, p[0]*.02 if f["vista"] == "-y" else p[5]*5]])


def lm(f, x, e, n):
    """Levenberg-Marquardt con derivadas numericas. e: escala de cada variable."""
    r, l = f(x), 1e-2
    for _ in range(n):
        J = np.column_stack([(f(x + e*1e-3*(np.arange(len(x)) == i)) - r)/1e-3 for i in range(len(x))]); A, g = J.T @ J, J.T @ r; antes = r @ r
        for _ in range(10):
            y = x - e*np.linalg.solve(A + l*np.diag(np.diag(A) + 1e-9), g); q = f(y)
            if np.isfinite(q).all() and q @ q < antes: x, r, l = y, q, l*.3; break
            l *= 5
        if antes - r @ r < 1e-6*antes: break
    return x, r


def inicio(v): r, u = np.array(VISTA[v], float); return np.array([*(np.array([0, 0, D0["alto_total_con_tapa"]/2]) - np.cross(u, r)*200), 0, 0, 0, LENTE])


CAMS = [lm(lambda p: residuo(p, P[k], nubes(D0)), inicio(P[k]["vista"]), ECAM, 200)[0] for k in N]


def ajustar(libres):
    x0 = np.array([D0[k] for k in libres]); m = 7*len(N)
    mezcla = lambda x: {**D0, **{k: max(float(v), .2) for k, v in zip(libres, x)}}
    def f(t): X = nubes(mezcla(t[m:])); return np.concatenate([residuo(t[7*i:7*i+7], P[k], X) for i, k in enumerate(N)] + [(t[m:] - x0)*.05])
    t, r = lm(f, np.concatenate([*CAMS, x0]), np.concatenate([np.tile(ECAM, len(N)), np.full(len(x0), .1)]), 80); return t, mezcla(t[m:]), r


# Las alturas medidas y las fotos difieren un poco: la forma se estima con las alturas libres y las camaras se resuelven con las medidas.
ALTURAS = ["alto_vidrio", "tapa_alto"]; _, lib, r0 = ajustar(LIBRES + ALTURAS); print("SEGUN FOTOS", {k: round(lib[k], 1) for k in ALTURAS}, "coste", round(float(r0 @ r0), 1)); D0.update({k: lib[k] for k in LIBRES})
t, d, r = ajustar([]); X = nubes(d); sal = {}
for i, k in enumerate(N):
    p = t[7*i:7*i+7]; e = ejes(p, P[k]["vista"]); q = residuo(p, P[k], X)[:-2]
    sal[k] = {"foto": P[k]["foto"], "pos_mm": list(p[:3]), "derecha": list(e[0]), "arriba": list(e[1]), "frente": list(e[2]), "focal_px": p[6]*1000}
    print("CAMARA", k, "pos", p[:3].round(), "focal", round(p[6]*1000), "error medio px", np.abs(q).mean().round(2), "max", np.abs(q).max().round(1)); print("  puntos", q.round(1).tolist())
print("COSTE", round(float(r @ r), 1), "ESTIMADO", {k: round(d[k], 2) for k in LIBRES})
if "--contraste" in sys.argv:
    for k in ("alto_total_con_tapa", "alto_vidrio", "vidrio_diametro", "tapa_alto"): _, e, q = ajustar([k]); print("CONTRASTE", k, round(e[k], 1), "coste", round(float(q @ q), 1))
if "--escribir" in sys.argv:
    (ENV/"camaras.json").write_text(json.dumps(sal, indent=1), encoding="utf-8")
    for k in LIBRES: _D[k]["valor"] = round(d[k], 2)
    (ENV/"medidas.json").write_text("{\n" + ",\n".join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in _D.items()) + "\n}\n", encoding="utf-8"); print("OK escrito")
