"""Mallas de los envases redondos: convierte un perfil (radio, altura) en mm en un solido de revolucion."""
import importlib.util
import bpy, bmesh
import numpy as np
from comun import ENV, MM, _D

SEG = 128                                                              # densidad de malla (no es una medida)
_e = importlib.util.spec_from_file_location("silueta", ENV / "scripts" / "silueta.py"); si = importlib.util.module_from_spec(_e); _e.loader.exec_module(si)


def numeros(): return {k: float(v["valor"]) for k, v in _D.items() if isinstance(v, dict) and isinstance(v["valor"], (int, float))}
def suave(me): me.shade_smooth(); me.set_sharp_from_angle(angle=np.radians(40))


def curva(P, n):
    """Catmull-Rom centripeta por los puntos P, repartida en n puntos de igual separacion."""
    P = np.asarray(P, float); P = np.vstack([2*P[0] - P[1], P, 2*P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        p = P[i-1:i+3]; t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)**.5)]); x = np.linspace(t[1], t[2], 40, endpoint=False)[:, None]
        a = [(t[k+1] - x)/(t[k+1] - t[k])*p[k] + (x - t[k])/(t[k+1] - t[k])*p[k+1] for k in range(3)]
        b = [(t[k+2] - x)/(t[k+2] - t[k])*a[k] + (x - t[k])/(t[k+2] - t[k])*a[k+1] for k in range(2)]
        out.append((t[2] - x)/(t[2] - t[1])*b[0] + (x - t[1])/(t[2] - t[1])*b[1])
    q = np.vstack(out + [P[-2:-1]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); return np.column_stack([np.interp(np.linspace(0, s[-1], n), s, q[:, k]) for k in range(q.shape[1])])


def fino(p, n): return curva(p, (len(p) - 1)*n + 1).tolist()


def barrer(nombre, eje, r, gris, lados=14):
    """Tubo macizo de radio r a lo largo del eje."""
    c = np.asarray(eje, float); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; U = np.cross(T, [0, 1, 0]); U /= np.linalg.norm(U, axis=1)[:, None]; W = np.cross(T, U)
    g = np.linspace(0, 2*np.pi, lados, endpoint=False); v = np.concatenate([p + r*np.outer(np.cos(g), u) + r*np.outer(np.sin(g), w) for p, u, w in zip(c, U, W)]); n = len(c)
    f = [(a*lados + j, a*lados + (j + 1) % lados, (a + 1)*lados + (j + 1) % lados, (a + 1)*lados + j) for a in range(n - 1) for j in range(lados)] + [tuple(range(lados - 1, -1, -1)), tuple(range((n - 1)*lados, n*lados))]
    return malla(nombre, v, f, gris)


def girar(perfil, n=SEG, cerrar=True):
    """Vertices y caras. Un punto con radio 0 es un vertice en el eje; un extremo con radio mayor se cierra con una cara plana."""
    g = np.linspace(0, 2*np.pi, n, endpoint=False); v, c, aros = [], [], []
    for r, z in perfil:
        k = len(v)
        if r < 1e-6: v.append((0, 0, z)); aros.append([k])
        else: v += [(r*np.cos(t), r*np.sin(t), z) for t in g]; aros.append(list(range(k, k + n)))
    for a, b in zip(aros, aros[1:]):
        for j in range(n):
            i = (j + 1) % n
            c.append((a[j], a[i], b[i], b[j]) if len(a) == len(b) == n else (a[0], b[i], b[j]) if len(a) == 1 else (a[j], a[i], b[0]))
    if not cerrar: return v, c
    if len(aros[0]) > 1: c.append(tuple(reversed(aros[0])))
    if len(aros[-1]) > 1: c.append(tuple(aros[-1]))
    return v, c


def objeto(nombre, perfil, gris, seg=None, cerrar=True):
    return malla(nombre, *girar(perfil, seg or SEG, cerrar), gris)


def malla(nombre, v, c, gris):
    me = bpy.data.meshes.new(nombre); me.from_pydata((np.array(v)*MM).tolist(), [], c); me.validate()
    o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    mt = bpy.data.materials.new("gris_" + nombre); mt.use_nodes = True; b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[gris]*3, 1); b.inputs["Roughness"].default_value = .5; me.materials.append(mt); suave(me); return o


def informe(o):
    me = o.data; me.calc_loop_triangles(); v = np.array([p.co[:] for p in me.vertices])/MM; bm = bmesh.new(); bm.from_mesh(me)
    print("MEDIDA", o.name, "min", v.min(0).round(2), "max", v.max(0).round(2), "tris", len(me.loop_triangles), "abiertas", sum(not e.is_manifold for e in bm.edges),
          "giro mal", sum(e.is_manifold and not e.is_contiguous for e in bm.edges), "volumen ml", round(bm.calc_volume(signed=True)*1e6, 1)); bm.free()
