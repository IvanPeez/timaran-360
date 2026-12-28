"""Convierte puntos leidos en las fotos a milimetros con la camara calculada (requiere 02_camaras.py).
Uso: blender -b --factory-startup --python scripts/04_leer_perfil.py"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import RAIZ, crudo
C = json.loads((RAIZ/"scripts/camaras.json").read_text(encoding="utf-8"))
P = json.loads((RAIZ/"scripts/perfil_puntos.json").read_text(encoding="utf-8"))


def a_plano(cam, uv, eje, valor):
    c = C[cam]
    f = c["focal_px"]
    dr = np.array(c["frente"]) + (uv[0]-450)/f*np.array(c["derecha"]) - (uv[1]-800)/f*np.array(c["arriba"])
    o = np.array(c["pos_mm"])
    return o + dr*(valor - o[eje])/dr[eje]


print("SILUETA fila: z | semiancho | semifondo")
for n, d in P["silueta"].items():
    s = []
    for cam, eje, lat in (("frente", 1, 0), ("atras", 1, 0), ("lado", 0, 1)):
        if cam in d:
            y, x0, x1 = d[cam]
            a, b = a_plano(cam, (x0, y), eje, 0), a_plano(cam, (x1, y), eje, 0)
            s.append(f"{cam}: z {(a[2]+b[2])/2:5.1f} semi {abs(b[lat]-a[lat])/2:5.1f}")
    print(f"  {n:22s}", " | ".join(s))
bv = crudo("fondo_maximo")/2 - crudo("saliente_puntas")
for n, d in P["frontal"].items():
    q = a_plano("frente", d["uv"], 1, -(bv + d.get("fuera", 0)))
    print("FRONTAL", n, q.round(1))
