"""Fase 1: silueta, hombros, panel y tapa, sin puntas ni hoyuelos.
Uso: blender -b --factory-startup --python scripts/01_forma_base.py"""
import sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import RAIZ, MM, m, crudo

# Densidad de malla (no son medidas del envase)
COLS, PASO_Z, SEG_TAPA = 132, 1.6 * MM, 96
FINO = np.array([0, .25, .5, .75, 1, 1.5, 2.2]) * m("panel_ancho_pared")

TIPO = np.array(crudo("perfil_hombro"), float)
TIPO[:, :3] *= MM
N = crudo("exponente_planta")
A = m("ancho_maximo") / 2 - m("saliente_puntas")
B = m("fondo_maximo") / 2 - m("saliente_puntas")


def pchip(x, y, q, tangente=None):
    """Interpolacion cubica monotona (sin ondas en el hombro)."""
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    s = np.zeros_like(y)
    ok = d[:-1] * d[1:] > 0
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    s[1:-1][ok] = ((w1 + w2)[ok]) / (w1[ok] / d[:-1][ok] + w2[ok] / d[1:][ok])
    s[0], s[-1] = d[0] if tangente is None else tangente, d[-1]          # abajo sale vertical, sin quiebre con el cuerpo
    i = np.clip(np.searchsorted(x, q) - 1, 0, len(h) - 1)
    t = (q - x[i]) / h[i]
    return ((2*t**3 - 3*t**2 + 1) * y[i] + (t**3 - 2*t**2 + t) * h[i] * s[i]
            + (-2*t**3 + 3*t**2) * y[i+1] + (t**3 - t**2) * h[i] * s[i+1])


def filas():
    """Lista de secciones (z, semiancho, semifondo, exponente) de abajo hacia arriba."""
    r = m("base_radio_canto")
    f = [(r * (1 - np.sin(a)), A - r * (1 - np.cos(a)), B - r * (1 - np.cos(a)), N)
         for a in np.linspace(np.pi / 2, 0, 6)]
    z0, z1 = m("panel_borde_inferior_z"), m("panel_borde_inferior_z") + m("panel_frontal_alto")
    zh = TIPO[-1, 0]
    finos = np.concatenate([z0 + FINO, z1 - FINO])
    grueso = np.arange(r + PASO_Z, zh, PASO_Z)
    grueso = [z for z in grueso if np.min(np.abs(finos - z)) > PASO_Z * .45 and zh - z > PASO_Z * .4]
    f += [(z, A, B, N) for z in sorted([*finos, *grueso])]
    p = TIPO[::-1].copy()
    p[0, 1:] = A, B, N
    t = np.concatenate([[0], np.cumsum(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1])))])
    q = np.linspace(0, t[-1], 34)
    f += list(zip(*[pchip(t, p[:, k], q, 0 if k else 1) for k in range(4)]))
    return f


def angulos():
    """Columnas repartidas por longitud de arco, con refuerzo en los bordes laterales del panel."""
    a = np.linspace(0, 2 * np.pi, 40001)
    x, y = curva(a, A, B, N)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    base = np.interp(np.linspace(0, s[-1], COLS, endpoint=False), s, a)
    xp = m("panel_frontal_ancho") / 2 - FINO
    c = np.arccos((xp / A) ** (N / 2))
    fin = np.concatenate([2 * np.pi - c, np.pi + c])          # mitad delantera (y < 0)
    sf, sb = np.interp(fin, a, s), np.interp(base, a, s)
    paso = s[-1] / COLS
    base = [b for b, q in zip(base, sb) if np.min(np.abs(sf - q)) > paso * .4]
    return np.sort(np.concatenate([base, fin]))


def curva(a, sa, sb, n):
    c, s = np.cos(a), np.sin(a)
    return sa * np.sign(c) * np.abs(c) ** (2 / n), sb * np.sign(s) * np.abs(s) ** (2 / n)


def hundido(x, z):
    """0 fuera del panel, 1 en su fondo. Rectangulo de esquinas redondeadas."""
    r, ph, pw = m("panel_radio_esquina"), m("panel_frontal_alto") / 2, m("panel_frontal_ancho") / 2
    zc = m("panel_borde_inferior_z") + ph
    dx, dz = np.abs(x) - (pw - r), abs(z - zc) - (ph - r)
    d = np.hypot(np.maximum(dx, 0), max(dz, 0)) + np.minimum(np.maximum(dx, dz), 0) - r
    t = np.clip(-d / m("panel_ancho_pared"), 0, 1)
    return t * t * (3 - 2 * t)


def objeto(nombre, verts, caras, color):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras)
    me.validate()
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(ob)
    mat = bpy.data.materials.new("gris_" + nombre)
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*[color] * 3, 1)
    bs.inputs["Roughness"].default_value = .55
    me.materials.append(mat)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=np.radians(50))
    return ob


def anillos(rings):
    """Une anillos de igual cantidad de puntos y cierra ambos extremos."""
    n = len(rings[0])
    v = [tuple(map(float, p)) for r in rings for p in r]
    c = [(i*n + j, i*n + (j+1) % n, (i+1)*n + (j+1) % n, (i+1)*n + j)
         for i in range(len(rings) - 1) for j in range(n)]
    c += [tuple(reversed(range(n))), tuple(range((len(rings)-1)*n, len(rings)*n))]
    return v, c


def vidrio():
    a, rings = angulos(), []
    for z, sa, sb, n in filas():
        x, y = curva(a, sa, sb, n)
        y = np.where(y < 0, y + m("panel_profundidad") * hundido(x, z), y)
        rings.append(np.column_stack([x, y, np.full_like(x, z)]))
    return objeto("vidrio", *anillos(rings), .55)


def tapa():
    r, b = m("tapa_diametro") / 2, m("tapa_bisel")
    z1 = m("alto_total_con_tapa")
    z0 = z1 - m("tapa_alto")
    q = np.linspace(0, np.pi / 2, 5)
    perfil = [(r - b + b*np.sin(t), z0 + b - b*np.cos(t)) for t in q]
    perfil += [(r - b + b*np.cos(t), z1 - b + b*np.sin(t)) for t in q]
    g = np.linspace(0, 2*np.pi, SEG_TAPA, endpoint=False)
    return objeto("tapa", *anillos([np.column_stack([R*np.cos(g), R*np.sin(g), np.full_like(g, z)])
                                    for R, z in perfil]), .12)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    u = bpy.context.scene.unit_settings
    u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
    for ob in (vidrio(), tapa()):
        me = ob.data
        v = np.array([p.co[:] for p in me.vertices]) / MM
        me.calc_loop_triangles()
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me)
        print("MEDIDA", ob.name, "min", v.min(0).round(2), "max", v.max(0).round(2), "tris", len(me.loop_triangles),
              "abiertas", sum(not e.is_manifold for e in bm.edges), "volumen_ml", round(bm.calc_volume(signed=True)*1e6, 1))
        bm.free()
    bpy.ops.wm.save_as_mainfile(filepath=str(RAIZ / "blender" / "envase_trabajo.blend"))


if __name__ == "__main__":
    main()
