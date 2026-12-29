"""Cuerpo de vidrio de Rassas como secciones horizontales, en mm. Lo usan 02_camaras.py y 01_forma_base.py.
Contorno de frente: lados abombados y esquinas de superelipse. Planta: caras delantera y trasera mas gruesas al centro."""
import numpy as np

CLAVES = ("ancho_maximo", "alto_vidrio_sin_tapa", "lado_z_maximo", "lado_entra_abajo", "lado_entra_arriba",
          "esquina_baja_x", "esquina_baja_z", "esquina_baja_exp", "esquina_alta_x", "esquina_alta_z", "esquina_alta_exp",
          "fondo_centro_abajo", "fondo_centro_medio", "fondo_centro_arriba", "cara_abombado", "lateral_abombado")


def semiancho(z, d):
    zm, H = d["lado_z_maximo"], d["alto_vidrio_sin_tapa"]
    w = d["ancho_maximo"]/2 - np.where(z < zm, d["lado_entra_abajo"]*((zm - z)/zm)**2, d["lado_entra_arriba"]*((z - zm)/(H - zm))**2)
    for k, t in (("baja", 1 - z/d["esquina_baja_z"]), ("alta", (z - H)/d["esquina_alta_z"] + 1)):
        p = d[f"esquina_{k}_exp"]; t = np.clip(t, 0, 1)
        w = w - d[f"esquina_{k}_x"]*(1 - (1 - t**p)**(1/p))
    return w


def semifondo(z, d):
    """Mitad del fondo en el centro de la cara: parabola por tres alturas (abajo, medio, arriba)."""
    t = z/d["alto_vidrio_sin_tapa"]; a, b, c = (d["fondo_centro_" + k]/2 for k in ("abajo", "medio", "arriba"))
    return a*(1 - t)*(1 - 2*t) + 4*b*t*(1 - t) + c*t*(2*t - 1)


def cara(x, z, d):
    """Distancia del plano medio a la cara delantera en x."""
    return semifondo(z, d) - d["cara_abombado"]*(x/(d["ancho_maximo"]/2))**2


def seccion(z, d, nx=13, ny=5):
    """Contorno de la seccion a la altura z, antihorario desde la esquina delantera izquierda. Sin redondeo de cantos."""
    w = float(semiancho(np.array(z, float), d)); s = d["lateral_abombado"]; we = w - s
    u = np.linspace(-1, 1, nx); x = u*we; y = cara(x, z, d); ye = y[-1]
    v = np.linspace(-1, 1, ny)[1:-1]; xl = we + s*(1 - v**2)
    return np.concatenate([np.column_stack([x, -y]), np.column_stack([xl, v*ye]), np.column_stack([x[::-1], y]), np.column_stack([-xl, -v*ye])])


def alturas(d, n=14):
    H, a, b = d["alto_vidrio_sin_tapa"], d["esquina_baja_z"], d["esquina_alta_z"]
    q = 1 - np.cos(np.linspace(0, np.pi/2, n))
    return np.concatenate([a*q, np.linspace(a, H - b, n)[1:-1], H - b*q[::-1]])
