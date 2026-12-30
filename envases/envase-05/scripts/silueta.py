"""Perfiles (radio, altura) del Bala, en mm, de abajo hacia arriba. Los usan los scripts redondo_* de envases/comun."""
import numpy as np

PREFIJO, TITULO = "bala", "Bala, 30 ml"
COLOR = {"vidrio": .55, "tapa": .12}                                   # grises de la fase 1
LIBRES = ("cupula_alto", "base_radio")                                # medidas que se calculan con las fotos


def arco(r, z, a, b, g0, g1, n):
    """Cuarto de elipse con centro (r, z) y semiejes a, b."""
    g = np.radians(np.linspace(g0, g1, n)); return [(r + a*np.cos(t), z + b*np.sin(t)) for t in g]


def vidrio(d, n=8):
    R, H, a, b = d["vidrio_diametro"]/2, d["alto_vidrio"], d["base_radio"], d["hombro_radio"]
    return arco(R - a, a, a, a, -90, 0, n) + arco(R - b, H - b, b, b, 0, 90, n)


def tapa(d, n=24):
    """Cilindro y cupula. El ultimo punto queda en el eje."""
    R, T, k, h = d["tapa_diametro"]/2, d["alto_total_con_tapa"], d["tapa_bisel"], d["cupula_alto"]
    return arco(R - k, T - d["tapa_alto"] + k, k, k, -90, 0, 4) + arco(0, T - h, R, h, 0, 90, n)


def partes(d): return {"vidrio": vidrio(d), "tapa": tapa(d)}           # objetos del modelo
def convexas(d): return partes(d)                                      # trozos sin entrantes, para calcular las camaras
