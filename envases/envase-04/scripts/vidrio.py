"""Vidrio del cintura con boquilla abierta y hueco interior. Lo usa 10_muestra_vidrio.py."""
import importlib.util
from pathlib import Path
import bmesh
import numpy as np
from comun import MM, crudo
import silueta as si
_e = importlib.util.spec_from_file_location("forma", Path(__file__).resolve().parent / "01_forma_base.py"); F = importlib.util.module_from_spec(_e); _e.loader.exec_module(F)
D, H, T = F.D, F.H, F.T


def cavidad():
    """Hueco con la misma familia de curvas que el cuerpo: se estrecha en la cintura y su techo sube hacia la boca."""
    b, sube = crudo("pared_base"), crudo("cavidad_sube"); r, ca, cb = crudo("cavidad_radios")
    d = {**D, "esquina_radio": r, "canto_alto_radio": ca, "canto_bajo_radio": cb, "hombro_sube": sube, "boquilla_alto": 0, "alto_total": si.borde(D) - crudo("pared_alta") - b + sube, "boquilla_diametro": 2*crudo("boca_radio") + 2}
    for k in ("ancho", "fondo"): d["base_" + k], d[k + "_cuarto"], d[k + "_medio"], d[k] = crudo("cavidad_" + k)
    a = [*si.lados(d, F.ESQUINA, F.CARA, F.CANTO, F.TRAMOS), *si.hombro(d, F.ESQUINA, F.CARA, F.HOMBRO)]
    return F.objeto("cavidad", *F.anillos([x + [0, 0, b] for x in a]), .55)


def boca(z0):
    r, b = crudo("boca_radio"), crudo("boquilla_bisel"); q = np.linspace(0, np.pi/2, 5)
    return F.objeto("boca", *F.anillos([F.circulo(*p) for p in [(r, z0)] + [(r + b - b*np.cos(t), T - b + b*np.sin(t)) for t in q] + [(r + b, T + 1)]]), .55)


def cuello():
    R, b = D["boquilla_diametro"]/2, crudo("boquilla_bisel"); q = np.linspace(0, np.pi/2, 5)
    return F.objeto("cuello", *F.anillos([F.circulo(*p) for p in [(R, H - 4)] + [(R - b + b*np.cos(t), T - b + b*np.sin(t)) for t in q]]), .55)


def exterior(): o = F.cuerpo(); F.boole(o, cuello(), "UNION"); return o


def volumen(o): b = bmesh.new(); b.from_mesh(o.data); r = b.calc_volume(signed=True)*1e6, sum(not e.is_manifold for e in b.edges); b.free(); return r


def real():
    """Vidrio macizo con su hueco: el que se fotografia. Devuelve el objeto y la capacidad hasta el hombro y hasta el borde (ml)."""
    o, k = exterior(), cavidad(); c0 = volumen(k)[0]; F.boole(k, boca(si.borde(D) - crudo("pared_alta") - 3), "UNION"); c1 = volumen(k)[0] - np.pi*(crudo("boca_radio") + crudo("boquilla_bisel"))**2/1000
    F.boole(o, k, "DIFFERENCE"); o.data.name = "vidrio"; return o, c0, c1


def piel():
    """Solo la cara de afuera, con la boca abierta hasta el hombro."""
    o = exterior(); F.boole(o, boca(H + .2), "DIFFERENCE"); o.name = "piel"; return o
