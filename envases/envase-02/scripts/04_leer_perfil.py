"""Pasa a milimetros los puntos leidos de la tapa, con las camaras calculadas (despues de 02_camaras.py).
Uso: blender -b --factory-startup --python envases/envase-02/scripts/04_leer_perfil.py -- --envase envase-02"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV
C = json.loads((ENV/"camaras.json").read_text(encoding="utf-8"))
for n, d in json.loads((ENV/"perfil_puntos.json").read_text(encoding="utf-8")).items():
    if n == "nota": continue
    c, eje = C[n], d["eje"]; o = np.array(c["pos_mm"])
    for k in ("cordon_izq", "cordon_der", "cono"):
        s = []
        for u, v in d[k]:
            r = np.array(c["frente"]) + (u - 450)/c["focal_px"]*np.array(c["derecha"]) - (v - 800)/c["focal_px"]*np.array(c["arriba"])
            q = o - r*o[eje]/r[eje]; s.append(f"({q[1 - eje]:.1f}, z {q[2]:.1f})")
        print("PERFIL", n, k, *s)
