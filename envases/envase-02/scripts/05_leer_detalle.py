"""Pasa a milimetros la S de la tapa (sobre el cono), el tubo y la valvula (en el plano medio). Imprime; los valores van a medidas.json.
Uso: blender -b --factory-startup --python envases/envase-02/scripts/05_leer_detalle.py -- --envase envase-02"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, crudo
C = json.loads((ENV/"camaras.json").read_text(encoding="utf-8")); P = json.loads((ENV/"detalle_puntos.json").read_text(encoding="utf-8"))
z0 = crudo("alto_total_con_tapa") - crudo("tapa_alto"); k = (crudo("tapa_cono_radio_alto") - crudo("tapa_radio_inferior"))/(crudo("tapa_cono_z_alto") - z0)


def rayo(n, u, v):
    c = C[n]; return np.array(c["pos_mm"]), np.array(c["frente"]) + (u - 450)/c["focal_px"]*np.array(c["derecha"]) - (v - 800)/c["focal_px"]*np.array(c["arriba"])


def plano(n, eje, pts):
    out = []
    for u, v in pts: o, r = rayo(n, u, v); q = o - r*o[eje]/r[eje]; out.append([round(float(q[1 - eje]), 1), round(float(q[2]), 1)])
    return out


s = []
for u, v in P["s"]:
    o, r = rayo("lado_derecho", u, v); f = lambda t: np.hypot(*(o + r*t)[:2]) - (crudo("tapa_radio_inferior") + k*((o + r*t)[2] - z0) + .8)
    t = np.linspace(100, 200, 4001); g = np.array([f(x) for x in t]); i = int(np.argmax(g < 0)); q = o + r*t[i]
    s.append([round(float(np.degrees(np.arctan2(q[1], q[0]))), 1), round(float(q[2]), 1)])
print("S grados, z", s); print("TUBO x, z", plano("frente", 1, P["tubo_frente"])); print("TUBO y, z", plano("lado_derecho", 0, P["tubo_lado"])); print("VALVULA x, z", plano("frente", 1, P["valvula"]))
