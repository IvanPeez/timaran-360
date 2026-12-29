"""Cuerpo de vidrio del corrugado como secciones horizontales, en mm. Lo usan 02_camaras.py y 01_forma_base.py.
Bloque de caras planas, algo mas ancho en la base: planta rectangular de esquinas redondas, con cantos redondeados arriba y abajo."""
import numpy as np

CLAVES = ("ancho", "fondo", "base_ancho", "base_fondo", "esquina_radio", "canto_alto_radio", "canto_bajo_radio")


def alto(d): return d["alto_total"] - d["boquilla_alto"]


def seccion(z, d, n=8, m=0):
    """Contorno antihorario a la altura z. n: puntos por esquina; m: puntos intermedios en cada cara."""
    a, b, H = d["canto_bajo_radio"], d["canto_alto_radio"], alto(d)
    t = max(1 - z/a, 1 - (H - z)/b, 0); q = (a if z < a else b)*(1 - np.sqrt(max(1 - t*t, 0)))   # cuanto se mete el canto
    u = 1 - z/H; x, y = (d[k] + (d["base_" + k] - d[k])*u for k in ("ancho", "fondo")); x, y = x/2 - q, y/2 - q; r = max(d["esquina_radio"] - q, .4); out = []
    for k, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        g = np.linspace(-np.pi/2, 0, n) + k*np.pi/2; out.append(np.column_stack([sx*(x - r) + r*np.cos(g), sy*(y - r) + r*np.sin(g)]))
    if not m: return np.concatenate(out)
    s = np.linspace(0, 1, m + 2)[1:-1, None]; return np.concatenate([p for k in range(4) for p in (out[k], out[k][-1] + (out[(k+1) % 4][0] - out[k][-1])*s)])


def alturas(d, n=9, m=0):
    H, a, b = alto(d), d["canto_bajo_radio"], d["canto_alto_radio"]; g = np.linspace(0, np.pi/2, n)
    return np.concatenate([a*(1 - np.cos(g)), np.linspace(a, H - b, m + 2)[1:-1], H - b*(1 - np.cos(g[::-1]))])
