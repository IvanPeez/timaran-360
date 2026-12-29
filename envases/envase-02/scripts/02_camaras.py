"""Calcula a la vez la camara de cada foto y las medidas estimadas del vidrio, dejando fijas las del usuario.
Uso: blender -b --factory-startup --python envases/envase-02/scripts/02_camaras.py -- --envase envase-02 [--escribir]
--escribir guarda camaras.json y actualiza en medidas.json solo lo que no esta confirmado."""
import json, sys
from pathlib import Path
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, _D, crudo
import silueta as si

W, H = 900, 1600
P = {k: v for k, v in json.loads((ENV/"camaras_puntos.json").read_text(encoding="utf-8")).items() if k != "nota"}
VISTA = {"-y": ((1, 0, 0), (0, 0, 1)), "+y": ((-1, 0, 0), (0, 0, 1)), "-x": ((0, -1, 0), (0, 0, 1)), "+x": ((0, 1, 0), (0, 0, 1)),
         "+z": ((1, 0, 0), (0, 1, 0)), "-z": ((-1, 0, 0), (0, 1, 0))}       # derecha y arriba de la imagen
CAP = ("tapa_radio_inferior", "tapa_radio_cordon", "tapa_radio_cara")
LIBRES = [k for k in si.CLAVES + CAP if not _D[k]["confirmado"] and "en_fotos" not in _D[k]]
D0 = {k: float(_D[k].get("en_fotos", crudo(k))) for k in si.CLAVES + CAP}
D0.update({k: float(crudo(k)) for k in ("alto_total_con_tapa", "tapa_alto")})
AN = np.linspace(0, 2*np.pi, 120, endpoint=False); DIR = np.column_stack([np.cos(AN), np.sin(AN)])
ARO = np.column_stack([np.cos(AN), np.sin(AN)])


def ejes(p, v):
    r, u = np.array(VISTA[v], float); B = np.array([r, u, np.cross(u, r)])      # filas: derecha, arriba, frente
    a, b, c = p[3:6]
    ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    R = np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
    return R @ B


def proy(p, v, X):
    q = (X - p[:3]) @ ejes(p, v).T; k = p[6]*1000/q[:, 2]
    return np.column_stack([W/2 + k*q[:, 0], H/2 - k*q[:, 1]])


def malla(d): return np.concatenate([np.column_stack([s := si.seccion(z, d), np.full(len(s), z)]) for z in si.alturas(d)])


def residuo_foto(p, f, d, X):
    ZT, ZB = d["alto_total_con_tapa"], d["alto_total_con_tapa"] - d["tapa_alto"]
    v = f["vista"]; q = proy(p, v, X); s = np.array(f["cuerpo"], float)
    out = list((s @ DIR.T - (q @ DIR.T).max(0)).max(1))                          # distancia con signo al contorno convexo
    aro = lambda r, z: proy(p, v, np.column_stack([ARO*r, np.full(len(ARO), z)]))
    if "tapa_inf" in f:
        a = aro(d["tapa_radio_inferior"], ZB); (l, r, c) = f["tapa_inf"]; i, j = a[:, 0].argmin(), a[:, 0].argmax()
        frente = -np.cross(np.array(VISTA[v][1], float), np.array(VISTA[v][0], float))
        k = (ARO @ frente[:2]).argmax()                                          # punto del aro mas cercano a la camara
        out += [a[i, 0] - l[0], a[j, 0] - r[0], (a[i, 1] - l[1])*.7, (a[j, 1] - r[1])*.7, a[k, 1] - c]
        out.append(aro(d["tapa_radio_cara"], ZT)[:, 1].min() - f["tapa_sup"])
        a = aro(d["tapa_radio_cordon"], ZT - 6); out += [(a[:, 0].min() - f["cordon"][0])*.6, (a[:, 0].max() - f["cordon"][1])*.6]
    elif "cordon" in f:
        a = aro(d["tapa_radio_cordon"], ZT - 6); c = f["cordon"]
        out += [a[:, 0].min() - c[0], a[:, 0].max() - c[1], a[:, 1].min() - c[2], a[:, 1].max() - c[3]]
        a = aro(d["tapa_radio_cara"], ZT); c = f["cara"]; out += [a[:, 0].min() - c[0], a[:, 0].max() - c[1], a[:, 1].min() - c[2], a[:, 1].max() - c[3]]
    return np.array(out + [(p[6] - 1.25)*20])


def inicio(v):
    f = np.cross(np.array(VISTA[v][1], float), np.array(VISTA[v][0], float)); f = f if f @ f else f
    dist = {"+z": 260, "-z": 170}.get(v, 200)
    return np.array([*(-f*dist + np.array([0, 0, 65 if v[1] != "z" else (100 if v == "+z" else 0)])), 0, 0, 0, 1.25])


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
        if mejora < 1e-3*(r @ r): break
    return x, r


ECAM = np.array([1, 1, 1, .01, .01, .01, .01]); N = list(P)


def ajustar(libres, fijos={}, n=40):
    d0 = {**D0, **fijos}; X = malla(d0)
    cams = [lm(lambda p: residuo_foto(p, P[k], d0, X), inicio(P[k]["vista"]), ECAM, 40)[0] for k in N]
    x0 = np.array([d0[k] for k in libres])
    s0 = np.array([.3 if "_exp" in k else max(abs(v)*.12, .8) for k, v in zip(libres, x0)])   # tope suave: nada se aleja sin que las fotos lo pidan
    lim = lambda x: {**d0, **{k: max(float(v), .05 if "exp" not in k else 1.3) for k, v in zip(libres, x)}}

    def f(t):
        d = lim(t[7*len(N):]); X = malla(d)
        return np.concatenate([residuo_foto(t[7*i:7*i+7], P[k], d, X) for i, k in enumerate(N)] + [(t[7*len(N):] - x0)/s0*.5])
    t, r = lm(f, np.concatenate([*cams, x0]), np.concatenate([np.tile(ECAM, len(N)), np.maximum(np.abs(x0)*.02, .05)]), n)
    return t, lim(t[7*len(N):]), r


t, d, r = ajustar(LIBRES)
X = malla(d); sal = {}
for i, k in enumerate(N):
    p = t[7*i:7*i+7]; e = ejes(p, P[k]["vista"]); q = residuo_foto(p, P[k], d, X)
    sal[k] = {"foto": P[k]["foto"], "pos_mm": list(p[:3]), "derecha": list(e[0]), "arriba": list(e[1]), "frente": list(e[2]), "focal_px": p[6]*1000}
    print("CAMARA", k, "pos", p[:3].round(), "focal", round(p[6]*1000), "error medio px", np.abs(q).mean().round(2), "max", np.abs(q).max().round(1))
print("COSTE", round(float(r @ r), 1))
print("ESTIMADO", {k: round(d[k], 2) for k in LIBRES})
print("FONDO centro abajo/medio/arriba", *(round(d["fondo_centro_" + k], 1) for k in ("abajo", "medio", "arriba")), "| en el borde lateral", round(2*float(si.cara(d["ancho_maximo"]/2 - d["lateral_abombado"], d["alto_vidrio_sin_tapa"]/2, d)), 1))
if "--contraste" in sys.argv:       # que valores preferirian las fotos para las medidas del usuario
    for k in ("ancho_maximo", "alto_total_con_tapa", "tapa_alto"):
        _, e, q = ajustar(LIBRES + [k]); print("CONTRASTE", k, round(e[k], 1), "coste", round(float(q @ q), 1))
if "--escribir" in sys.argv:
    (ENV/"camaras.json").write_text(json.dumps(sal, indent=1), encoding="utf-8")
    for k in LIBRES: _D[k]["valor"] = round(d[k], 2)
    lin = ",\n".join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in _D.items())
    (ENV/"medidas.json").write_text("{\n" + lin + "\n}\n", encoding="utf-8"); print("OK escrito")
