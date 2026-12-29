"""Pasa a milimetros la cuadricula leida en la foto de frente, sobre la cara delantera del modelo (despues de 02_camaras.py).
Uso: blender -b --factory-startup --python envases/envase-03/scripts/05_leer_relieve.py -- --envase envase-03"""
import json, sys
from pathlib import Path
import numpy as np
AQUI = Path(__file__).resolve().parent; sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, crudo
c = json.loads((ENV/"camaras.json").read_text(encoding="utf-8"))["frente"]; P = json.loads((ENV/"relieve_puntos.json").read_text(encoding="utf-8"))
H = crudo("alto_total") - crudo("boquilla_alto"); a, b = crudo("fondo")/2, crudo("base_fondo")/2; o, f, r, u = (np.array(c[k]) for k in ("pos_mm", "frente", "derecha", "arriba"))


def punto(x, y):
    d = f + (x - 450)/c["focal_px"]*r - (y - 800)/c["focal_px"]*u; k = (a - b)/H      # cara delantera: y = -(b + k z)
    return o + d*(-(b + k*o[2]) - o[1])/(d[1] + k*d[2])


X = np.array([punto(x, P["columnas_y"])[0] for x in P["columnas_x"]]); Z = np.array([punto(P["filas_x"], y)[2] for y in P["filas_y"]])
for n, v in (("COLUMNAS", X), ("FILAS", Z)): q = np.polyfit(np.arange(len(v)), v, 1); print(n, len(v), "paso", q[0].round(3), "primera", q[1].round(2), "ultima", (q[1] + q[0]*(len(v)-1)).round(2), "desvio max", abs(np.polyval(q, np.arange(len(v))) - v).max().round(2), v.round(1))
