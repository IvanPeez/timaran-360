"""Perfiles (radio, altura) del Ibiza, en mm, de abajo hacia arriba. Los usan 02_camaras.py y los scripts redondo_* de envases/comun."""
import numpy as np

PREFIJO, TITULO = "ibiza", "Ibiza, 250 ml"
COLOR = {"cuerpo": .4, "valvula": .7, "tapa": .8}                      # grises de la fase 1


def arco(r, z, a, b, g0, g1, n):
    """Tramo de elipse con centro (r, z) y semiejes a, b."""
    g = np.radians(np.linspace(g0, g1, n)); return [(r + a*np.cos(t), z + b*np.sin(t)) for t in g]


def bajo(d, n=24):
    """Del piso al canto donde se apoya la tapa: la base sube en curva hasta el ancho maximo."""
    R, r, h, e, c, z = d["cuerpo_diametro"]/2, d["base_diametro"]/2, d["base_curva_alto"], 2/d["base_curva_exponente"], d["apoyo_canto"], d["apoyo_z"]
    g = np.radians(np.linspace(0, 90, n)); q = [(r + (R - r)*np.sin(t)**e, h - h*np.cos(t)**e) for t in g]
    return q + arco(R - c, z - c, c, c, 0, 90, 6)


def anillo(d, n=9):
    """Aro donde encaja la tapa, con el hombro plano encima."""
    r, z0, z1 = d["anillo_diametro"]/2, d["anillo_z"], d["alto_hombro"]; b = (z1 - z0)/2
    return arco(r - b, z0 + b, b, b, -90, 90, n)


def cuerpo(d): k = d["cuello_diametro"]/2; return bajo(d) + [(k, d["apoyo_z"]), (k, d["anillo_z"])] + anillo(d)


def valvula(d):
    H, p, q, s = d["alto_hombro"], d["rosca_alto"], d["banda_alto"], d["valvula_alto"]; F, V, B, T = d["valvula_diametro"]/2, d["rosca_diametro"]/2, d["banda_diametro"]/2, d["boton_diametro"]/2
    f, c = d["falda_alto"], d["valvula_canto"]
    return [(F, H), (F, H + f*.7), (V, H + f)] + arco(V - c, H + p - c, c, c, 0, 90, 4) + [(B, H + p)] + arco(B - c/2, H + q - c/2, c/2, c/2, 0, 90, 4) + [(T, H + q)] + arco(T - c, H + s - c, c, c, 0, 90, 5)


def tapa_suelta(d):
    a, b, h, c = d["tapa_ancho_inferior"]/2, d["tapa_ancho_superior"]/2, d["tapa_alto"], d["tapa_canto"]
    return [(a, 0)] + arco(b - c, h - c, c, c, 0, 90, 6)


def tapa(d):
    """Puesta. Hueca: el cuerpo entra en la boca hasta que el escalon interior descansa en el suyo."""
    z, h, t, b, p = d["alto_total_con_tapa"] - d["tapa_alto"], d["tapa_hueco_diametro"]/2, d["alto_total_con_tapa"] - d["tapa_techo"], d["tapa_boca_diametro"]/2, d["apoyo_z"]
    return [(0, t), (h, t), (h, p), (b, p), (b, z)] + [(r, z + a) for r, a in tapa_suelta(d)] + [(0, z + d["tapa_alto"])]


def partes(d): return {"cuerpo": cuerpo(d), "valvula": valvula(d), "tapa": tapa(d)}


def convexas(d):
    """Trozos sin entrantes, para calcular las camaras. La tapa va aparte, apoyada en la mesa."""
    H = d["alto_hombro"]; k = d["cuello_diametro"]/2; v = valvula(d)
    return {"tapa": tapa_suelta(d), "cuerpo": bajo(d), "anillo": anillo(d), "cuello": [(k, d["apoyo_z"]), (k, d["anillo_z"])], "falda": v[:3], "rosca": [(d["rosca_diametro"]/2, H + d["falda_alto"])] + v[3:7],
            "banda": v[7:12], "boton": v[12:]}
