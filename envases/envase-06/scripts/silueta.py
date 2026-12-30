"""Perfiles (radio, altura) del Cartier, en mm, de abajo hacia arriba. Los usan los scripts redondo_* de envases/comun."""
import numpy as np

PREFIJO, TITULO = "cartier", "Cartier, 30 ml"
COLOR = {"vidrio": .55, "tapa": .12, "valvula": .7}                    # grises de la fase 1
LIBRES = ("disco_bajo_alto", "disco_medio_z", "disco_medio_alto", "disco_medio_diametro", "cuello_radio", "cuello_alto_radio", "remate_radio", "remate_alto")     # se calculan con las fotos

ABANICO = {"gajos": 20, "estrecho": 1.42, "rayos": (1.2, 3.8, .45, .35), "fondo": .75}     # dibujo de la base: dos estrias por gajo (40), rayos (de que alturas en mm se lee el dibujo, fuerza que queda arriba y parte del dibujo original) y cuanto se empareja el piso


def arco(r, z, a, b, g0, g1, n):
    """Cuarto de elipse con centro (r, z) y semiejes a, b."""
    g = np.radians(np.linspace(g0, g1, n)); return [(r + a*np.cos(t), z + b*np.sin(t)) for t in g]


def vidrio(d, n=8):
    R, H, a, b = d["vidrio_diametro"]/2, d["alto_vidrio"], d["base_radio"], d["hombro_radio"]
    return arco(R - a, a, a, a, -90, 0, n) + arco(R - b, H - b, b, b, 0, 90, n)


def alturas(d):
    """Alturas de la tapa: base, techo del disco bajo, piso y techo del disco medio, piso del remate, techo."""
    z, t = d["alto_total_con_tapa"] - d["tapa_alto"], d["alto_total_con_tapa"]; m = z + d["disco_medio_z"]
    return z, z + d["disco_bajo_alto"], m, m + d["disco_medio_alto"], t - d["remate_alto"], t


def disco(r, z0, z1, c, n=5): return arco(r - c, z0 + c, c, c, -90, 0, n) + arco(r - c, z1 - c, c, c, 0, 90, n)


def remate(d, n=6):
    _, _, _, _, z, t = alturas(d); r, c, h = d["remate_radio"], d["remate_canto"], d["remate_chaflan"]
    return [(d["cuello_alto_radio"], z), (r, z + h)] + arco(r - c, t - c, c, c, 0, 90, n)


def tapa(d):
    z0, z1, z2, z3, z4, _ = alturas(d); a, b, c = d["cuello_radio"], d["cuello_alto_radio"], d["disco_canto"]
    return disco(d["tapa_diametro"]/2, z0, z1, c) + [(a, z1), (a, z2)] + disco(d["disco_medio_diametro"]/2, z2, z3, c) + [(b, z3)] + remate(d)


def valvula(d): z = d["alto_total_con_tapa"] - d["tapa_alto"]; return [(d["collar_radio"], d["alto_vidrio"]), (d["collar_radio"], z)]     # anillo a la vista bajo la tapa


def partes(d): return {"vidrio": vidrio(d), "tapa": tapa(d), "valvula": valvula(d)}


def convexas(d):
    """Trozos sin entrantes, para calcular las camaras."""
    z0, z1, z2, z3, z4, _ = alturas(d); c = d["disco_canto"]
    return {"vidrio": vidrio(d), "disco_bajo": disco(d["tapa_diametro"]/2, z0, z1, c), "cuello": [(d["cuello_radio"], z1), (d["cuello_radio"], z2)], "disco_medio": disco(d["disco_medio_diametro"]/2, z2, z3, c),
            "cuello_alto": [(d["cuello_alto_radio"], z3), (d["cuello_alto_radio"], z4)], "remate": remate(d)}
