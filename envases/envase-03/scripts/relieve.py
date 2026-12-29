"""Vidrio del corrugado con cuadritos, boquilla abierta y hueco interior. Lo usa 10_muestra_vidrio.py."""
import importlib.util
from pathlib import Path
import bpy, bmesh
import numpy as np
from comun import MM, crudo
import silueta as si
_e = importlib.util.spec_from_file_location("forma", Path(__file__).resolve().parent / "01_forma_base.py"); F = importlib.util.module_from_spec(_e); _e.loader.exec_module(F)
D, H, T = F.D, F.H, F.T; SAL = crudo("cuadritos_saliente")


def bloque(d, dy, z0=0, nombre="vidrio"):
    """Cuerpo con las medidas d, corrido dy en fondo y z0 en altura."""
    return F.objeto(nombre, *F.anillos([np.column_stack([s := si.seccion(z, d, F.ESQUINA), np.full(len(s), z)]) + [0, dy, z0] for z in si.alturas(d, F.CANTO)]), .55)


def cavidad():
    (a, f), (ab, fb), (r, ca, cb) = (crudo("cavidad_" + k) for k in ("arriba", "abajo", "radios")); b = crudo("pared_base")
    return bloque({"ancho": a, "fondo": f, "base_ancho": ab, "base_fondo": fb, "esquina_radio": r, "canto_alto_radio": ca, "canto_bajo_radio": cb, "alto_total": H - crudo("pared_alta") - b, "boquilla_alto": 0}, SAL/2, b, "cavidad")


def boca(z0):
    r, b = crudo("boca_radio"), crudo("boquilla_bisel"); q = np.linspace(0, np.pi/2, 5)
    return F.objeto("boca", *F.anillos([F.circulo(*p) for p in [(r, z0)] + [(r + b - b*np.cos(t), T - b + b*np.sin(t)) for t in q] + [(r + b, T + 1)]]), .55)


def cuello():
    R, b = D["boquilla_diametro"]/2, crudo("boquilla_bisel"); q = np.linspace(0, np.pi/2, 5)
    return F.objeto("cuello", *F.anillos([F.circulo(*p) for p in [(R, H - 2)] + [(R - b + b*np.cos(t), T - b + b*np.sin(t)) for t in q]]), .55)


def cuadritos(filas, lados=4):
    """Troncos de piramide de esquinas redondas, en una sola malla. filas: cuantas, desde arriba. lados: puntos por esquina."""
    nc, x0, x1 = crudo("cuadritos_columnas"); nf, z0, z1 = crudo("cuadritos_filas"); a, b = crudo("cuadritos_lado"); r = crudo("cuadritos_radio"); V, C = [], []
    for z in np.linspace(z0, z1, nf)[:filas]:
        y = -(D["fondo"] + (D["base_fondo"] - D["fondo"])*(1 - z/H))/2 + SAL
        for x in np.linspace(x0, x1, nc):
            aros = []
            for s, h in ((a, -.3), (a, 0), (a + (b - a)*.4, SAL*.7), (b, SAL)):
                g = np.concatenate([np.linspace(0, np.pi/2, lados) + k*np.pi/2 for k in range(4)]); q = np.repeat(np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]]), lados, 0)*(s/2 - r)
                aros.append(np.column_stack([x + q[:, 0] + r*np.cos(g), np.full(len(g), y - h), z + q[:, 1] + r*np.sin(g)]))
            v, c = F.anillos(aros); C += [tuple(i + len(V) for i in k) for k in c]; V += v
    return F.objeto("cuadritos", V, C, .55)


def exterior(filas, lados=4):
    d = {**D, "fondo": D["fondo"] - SAL, "base_fondo": D["base_fondo"] - SAL}; o = bloque(d, SAL/2); F.boole(o, cuello(), "UNION"); 
    if filas: F.boole(o, cuadritos(filas, lados), "UNION")
    return o


def al_trasluz(filas):
    """Un cuadro por cuadrito, en el plano de la cara delantera y mirando hacia atras: es lo que se ve del relieve a traves de la cara trasera, que es lisa."""
    nc, x0, x1 = crudo("cuadritos_columnas"); nf, z0, z1 = crudo("cuadritos_filas"); s = crudo("cuadritos_lado")[0]/2 + .2; V = []
    for z in np.linspace(z0, z1, nf)[:filas]:
        y = -(D["fondo"] + (D["base_fondo"] - D["fondo"])*(1 - z/H))/2 + SAL + .05
        for x in np.linspace(x0, x1, nc): V += [(x + s, y, z - s), (x - s, y, z - s), (x - s, y, z + s), (x + s, y, z + s)]
    return F.objeto("al_trasluz", V, [tuple(range(k, k + 4)) for k in range(0, len(V), 4)], .55)


def volumen(o): b = bmesh.new(); b.from_mesh(o.data); r = b.calc_volume(signed=True)*1e6, sum(not e.is_manifold for e in b.edges); b.free(); return r


def real(filas):
    """Vidrio macizo con su hueco: el que se fotografia. Devuelve el objeto y la capacidad hasta el hombro y hasta el borde (ml)."""
    o, k = exterior(filas), cavidad(); c0 = volumen(k)[0]; F.boole(k, boca(H - crudo("pared_alta") - 1), "UNION"); c1 = volumen(k)[0] - np.pi*(crudo("boca_radio") + crudo("boquilla_bisel"))**2/1000
    F.boole(o, k, "DIFFERENCE"); o.data.name = "vidrio"; return o, c0, c1


def piel(filas):
    """Solo la cara de afuera, con la boca abierta hasta el hombro."""
    o = exterior(filas, 3); F.boole(o, boca(H + .2), "DIFFERENCE"); o.name = "piel"; return o
