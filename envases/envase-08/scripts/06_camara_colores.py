"""Camara de 05-colores.webp y sitio de los cuatro envases en la mesa, con la tapa puesta. Deja camara_colores.json y dice cuanto se aparta el modelo.
Uso: blender -b --factory-startup --python envases/envase-08/scripts/06_camara_colores.py -- --envase envase-08"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV
import redondo as R

W, H, D = 1500, 2000, R.numeros(); ORDEN = ["rosa", "rojo", "lila", "amarillo"]
TAPA = [[[218,640],[220,700],[221,760],[223,820],[224,870],[455,640],[458,700],[461,760],[465,820],[467,870]], [[504,640],[504,700],[504.5,760],[504.5,820],[504.5,870],[733,640],[735,700],[736,760],[738,820],[740,870]],
        [[769.5,640],[768.5,700],[767,760],[766,820],[764.5,870],[999,640],[1000,700],[1000,760],[1000.5,820],[1001,870]], [[1056,640],[1054,700],[1051,760],[1049,820],[1046.5,870],[1298.5,640],[1298,700],[1296,760],[1295,820],[1294.5,870]]]
CUERPO = [[[236,910],[465,910],[467,1190]], [[514,910],[515,980],[517,1050],[519,1190],[732,910],[732.5,1050],[733,1190]], [[773,910],[773,1050],[774,1190],[992,910],[990,1050],[988.5,1190]], [[1053.5,910],[1050,1050],[1048,1190],[1285,910],[1280,1050],[1274,1190]]]
ABAJO = [[[345,1345]], [[627,1347]], [[882,1347]], [[1160,1355]]]     # punto mas bajo de cada base
AN = np.linspace(0, 2*np.pi, 72, endpoint=False); ARO = np.column_stack([np.cos(AN), np.sin(AN)])


def nube(p): return np.concatenate([np.column_stack([r*ARO, np.full(len(ARO), z)]) for r, z in p])
T, C = nube(R.si.tapa(D)), nube([q for q in R.si.bajo(D) if q[1] < D["alto_total_con_tapa"] - D["tapa_alto"]] + [(D["cuerpo_diametro"]/2, D["alto_total_con_tapa"] - D["tapa_alto"])])


def ejes(a, b, c):
    ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c); B = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
    return np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]) @ B
def proy(t, X): q = (X - [0, t[0], t[1]]) @ ejes(0, t[2], t[3]).T; k = t[4]*1000/q[:, 2]; return np.column_stack([W/2 + k*q[:, 0], H/2 - k*q[:, 1]])
def dist(pts, X): return (np.array(pts, float) @ ARO.T - (X @ ARO.T).max(0)).max(1)


def f(t):
    out = []
    for i in range(4): s = np.array([t[5+2*i], t[6+2*i], 0]); out += [dist(TAPA[i], proy(t, T + s)), dist(CUERPO[i] + ABAJO[i], proy(t, C + s))]
    return np.concatenate(out + [[t[8]*.05, (t[4] - 1.5)*3]])         # el segundo envase marca el origen en fondo


x = np.array([-420, 115, -.02, 0, 1.55, -100, 0, -33, 0, 33, 0, 105, 0.]); e = np.array([1, 1, .01, .01, .01] + [1]*8); r, l = f(x), 1e-2
for _ in range(80):
    J = np.column_stack([(f(x + e*1e-3*(np.arange(13) == i)) - r)/1e-3 for i in range(13)]); A, g = J.T @ J, J.T @ r; antes = r @ r
    for _ in range(12):
        y = x - e*np.linalg.solve(A + l*np.diag(np.diag(A) + 1e-9), g); q = f(y)
        if np.isfinite(q).all() and q @ q < antes: x, r, l = y, q, l*.3; break
        l *= 5
    if antes - r @ r < 1e-7*antes: break
print("CAMARA", x[:5].round(3), "SITIOS mm", x[5:].round(1).tolist()); print("ERROR px medio", np.abs(r[:-2]).mean().round(2), "max", np.abs(r[:-2]).max().round(1)); print(r[:-2].round(1).tolist())
b = ejes(0, x[2], x[3]); (ENV/"camara_colores.json").write_text(json.dumps({"foto": "05-colores.webp", "px": [W, H], "pos_mm": [0, x[0], x[1]], "derecha": list(b[0]), "arriba": list(b[1]), "frente": list(b[2]), "focal_px": x[4]*1000, "sitios_mm": {n: [x[5+2*i], x[6+2*i]] for i, n in enumerate(ORDEN)}}, indent=1), encoding="utf-8")
