"""Cuerpo de vidrio del cintura como secciones horizontales, en mm. Lo usan 02_camaras.py y 01_forma_base.py.
Planta rectangular de caras algo abombadas y esquinas redondas. Los lados se curvan hacia adentro y se reabren abajo; el hombro sube hacia el cuello."""
import numpy as np

CLAVES = ("ancho", "ancho_medio", "ancho_cuarto", "base_ancho", "fondo", "fondo_medio", "fondo_cuarto", "base_fondo", "abombado_ancho", "abombado_fondo",
          "esquina_radio", "canto_alto_radio", "canto_bajo_radio", "hombro_sube", "hombro_curva")


def alto(d): return d["alto_total"] - d["boquilla_alto"]        # donde empieza el cuello
def borde(d): return alto(d) - d["hombro_sube"]                 # borde del hombro


def medida(z, d, k):
    """Ancho o fondo a la altura z: curva suave por la base, un cuarto, la mitad y lo alto del cuerpo."""
    u = min(z/(borde(d) - d["canto_alto_radio"]), 1); t = (0, .25, .5, 1); v = (d["base_" + k], d[k + "_cuarto"], d[k + "_medio"], d[k])
    return sum(v[i]*np.prod([(u - t[j])/(t[i] - t[j]) for j in range(4) if j != i]) for i in range(4))


def seccion(z, d, n=6, m=5):
    """Contorno antihorario a la altura z. n: puntos por esquina; m: puntos intermedios en cada cara."""
    a, b, H = d["canto_bajo_radio"], d["canto_alto_radio"], borde(d)
    t = max(1 - z/a, 1 - (H - z)/b, 0); q = (a if z < a else b)*(1 - np.sqrt(max(1 - t*t, 0))); X, Y = medida(z, d, "ancho")/2, medida(z, d, "fondo")/2
    x, y = X - q, Y - q; r = max(d["esquina_radio"] - q, .3); out = []; s = np.linspace(0, 1, m + 2)[1:-1, None]
    for k, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        g = np.linspace(-np.pi/2, 0, n) + k*np.pi/2; out.append(np.column_stack([sx*(x - r) + r*np.cos(g), sy*(y - r) + r*np.sin(g)]))
    p = np.concatenate([p for k in range(4) for p in (out[k], out[k][-1] + (out[(k+1) % 4][0] - out[k][-1])*s)]); u, v = p[:, 0]/x, p[:, 1]/y
    return np.column_stack([p[:, 0] - d["abombado_ancho"]*u*v*v, p[:, 1] - d["abombado_fondo"]*v*u*u])


def alturas(d, n=7, m=14):
    H, a, b = borde(d), d["canto_bajo_radio"], d["canto_alto_radio"]; g = np.linspace(0, np.pi/2, n)
    return np.concatenate([a*(1 - np.cos(g)), np.linspace(a, H - b, m + 2)[1:-1], H - b*(1 - np.cos(g[::-1]))])


def lados(d, n=6, m=5, c=7, h=14): return np.stack([np.column_stack([s := seccion(z, d, n, m), np.full(len(s), z)]) for z in alturas(d, c, h)])


def hombro(d, n=6, m=5, pasos=10):
    """Del borde del cuerpo al circulo del cuello, subiendo."""
    p = seccion(borde(d), d, n, m); g = np.arctan2(p[:, 1], p[:, 0]); q = np.column_stack([np.cos(g), np.sin(g)])*d["boquilla_diametro"]/2
    return np.stack([np.column_stack([p*(1 - s) + q*s, np.full(len(p), borde(d) + d["hombro_sube"]*s**d["hombro_curva"])]) for s in np.linspace(0, 1, pasos + 1)[1:]])
