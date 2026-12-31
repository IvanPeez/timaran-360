"""Fase 5b: malla liviana, texturas android e ios, GLB y USDZ en export/final/.
Uso: blender -b --factory-startup --python envases/envase-07/scripts/41_exportar.py -- --envase envase-07 [color ...]   (sin nombres: todos; despues de 40_hornear.py)"""
import sys
from pathlib import Path
import numpy as np
AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
import vale
at = vale.atlas(); D = at.D
MARCO, ESQUINA = (.90, .92, 1.), 6           # brillo del borde y fila donde empieza la ventana
pared = [0, 0, 0, 0]                         # color y fuerza de los costados de la ventana: "pared" de cada color en materiales.json
V = vale.cargar("41_exportar.py", {
    '(AQUI / "materiales.json")': '(RAIZ / "materiales.json")',
    "if j < 8 and 4 <= i < 7: continue": ("if j < 6 and 6 <= i < 9: continue", 3),
    "((1.2 if mezcla == 1 else .92) if k == \"panel\" else 1.)": "((.85 if mezcla == 1 else .62) if k == \"panel\" else 1.)",      # la ventana se ve mas clara que las puntas
    "if i < 9: D.celda": "if i < 10: D.celda",
    "elif i == 9: D.celda": "elif i == 10: D.celda",
    '[m("saliente_puntas")]*9': ('[m("saliente_puntas")]*10', 2),
    "[.5]*9": "[.5]*10",
    "max(fl - .1*MM, 0)": ("0", 2)}, "exportar_vale")
_aristas = V.aristas


def aristas(T, contorno=0.):
    """Ademas de las puntas, marca la ventana: borde claro y costados mas oscuros, como en la foto de frente."""
    _aristas(T, contorno); L, vista = at.LADO, at.vistas()["panel"]; s = np.linspace(0, 1, 500)[:, None]
    x, y = vista["en"]; W, H = vista["px"]

    def poner(P, color, fuerza, ancho):
        c = at.uv(P, vista)*L - .5; r = int(np.ceil(ancho*2)); a = np.zeros((L, L), np.float32)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                X, Y = np.round(c[:, 0]).astype(int) + dx, np.round(c[:, 1]).astype(int) + dy
                ok = (X >= x - 2) & (X < x + W + 2) & (Y >= y - 2) & (Y < y + H + 2)
                np.maximum.at(a, (Y[ok], X[ok]), (np.exp(-((X - c[:, 0])**2 + (Y - c[:, 1])**2)/ancho**2)*fuerza)[ok])
        a = a[..., None]; A = a + T[..., 3:]*(1 - a); T[..., :3] = (np.array(color)*a + T[..., :3]*T[..., 3:]*(1 - a))/A; T[..., 3:] = A

    recta = lambda p, q: p*(1 - s) + q*s
    for j in (0, 5):
        for i in range(ESQUINA, ESQUINA + 3):
            P, c0, c1, _ = D.corte(j, i); b0, b1 = P(0, 0), P(0, 1); borde = recta(b0, b1)
            t = s[:, 0]; k0, k1 = (c0[2] - b0[2])/(b1[2] - b0[2]), (c1[2] - b0[2])/(b1[2] - b0[2])
            canto = np.stack([np.interp(t, (0, k0, k1, 1), [q[e] for q in (b0, c0, c1, b1)]) for e in range(3)], -1)
            poner(np.concatenate([borde*(1 - k) + canto*k for k in np.linspace(.05, .95, 24)]), pared[:3], pared[3], 1.)
            poner(canto, MARCO, .45, .9); poner(borde, MARCO, .7, 1.1)
    a0, a1 = (D.COL[0] + D.SIG[0])/2, (D.COL[5] + D.SIG[5])/2
    for i in (ESQUINA, ESQUINA + 3): poner(np.array([D.sup(a0 + (a1 - a0)*k, D.FZ[i]) for k in np.linspace(0, 1, 1500)]), MARCO, .7, 1.1)


_pintar = V.pintar


def pintar(nombre, claro, op, mezcla, hor, d):
    pared[:] = d["pared"]; return _pintar(nombre, claro, op, mezcla, hor, d)


V.aristas, V.pintar = aristas, pintar
for d in V.FICHA["variantes"].values(): d["tapa"] = d.get("tapa_liviana", d.get("tapa")) or [V.FICHA["tapa_color"], 0, .10]      # el visor web oscurece los metales
if __name__ == "__main__": V.main()
