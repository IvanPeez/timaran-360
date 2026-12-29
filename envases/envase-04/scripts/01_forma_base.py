"""Fase 1 del cintura: cuerpo de vidrio con su cintura y boquilla abierta. Sin rosca, sin puntitos en la base y sin hueco interior.
Uso: blender -b --factory-startup --python envases/envase-04/scripts/01_forma_base.py -- --envase envase-04"""
import sys
from pathlib import Path
import bpy, bmesh
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, MM, crudo
import silueta as si

ESQUINA, CARA, CANTO, TRAMOS, HOMBRO, SEG = 8, 12, 8, 28, 16, 96                               # densidad de malla (no son medidas del envase)
D = {k: float(crudo(k)) for k in si.CLAVES + ("alto_total", "boquilla_alto", "boquilla_diametro")}; H, T = si.alto(D), D["alto_total"]


def suave(me): me.shade_smooth(); me.set_sharp_from_angle(angle=np.radians(40))


def objeto(nombre, verts, caras, color):
    me = bpy.data.meshes.new(nombre); me.from_pydata((np.asarray(verts)*MM).tolist(), [], caras); me.validate()
    o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    mt = bpy.data.materials.new("gris_" + nombre); mt.use_nodes = True; b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[color]*3, 1); b.inputs["Roughness"].default_value = .5; me.materials.append(mt); suave(me); return o


def anillos(aros):
    """Une secciones consecutivas del mismo numero de puntos y cierra la primera y la ultima."""
    n = len(aros[0]); c = [(i*n + j, i*n + (j+1) % n, (i+1)*n + (j+1) % n, (i+1)*n + j) for i in range(len(aros)-1) for j in range(n)]
    return [p for a in aros for p in a], c + [tuple(reversed(range(n))), tuple((len(aros)-1)*n + k for k in range(n))]


def circulo(r, z, n=SEG): g = np.linspace(0, 2*np.pi, n, endpoint=False); return np.column_stack([r*np.cos(g), r*np.sin(g), np.full(n, z)])


def cuerpo(): return objeto("vidrio", *anillos([*si.lados(D, ESQUINA, CARA, CANTO, TRAMOS), *si.hombro(D, ESQUINA, CARA, HOMBRO)]), .55)


def boquilla():
    """Cuello liso con la boca abierta hasta el hombro; el hueco del cuerpo llega en la fase 3."""
    R, r, b = D["boquilla_diametro"]/2, crudo("boca_radio"), crudo("boquilla_bisel"); q = np.linspace(0, np.pi/2, 5)
    perfil = [(R, H - 4)] + [(R - b + b*np.cos(t), T - b + b*np.sin(t)) for t in q] + [(r + b - b*np.sin(t), T - b + b*np.cos(t)) for t in q] + [(r, H + .2)]
    return objeto("boquilla", *anillos([circulo(*p) for p in perfil]), .55)


def boole(o, k, tipo):
    m = o.modifiers.new("b", "BOOLEAN"); m.operation, m.solver, m.object = tipo, "EXACT", k
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(k); suave(me)


def vidrio(): o = cuerpo(); boole(o, boquilla(), "UNION"); o.data.name = "vidrio"; return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
    o = vidrio(); me = o.data; me.calc_loop_triangles(); v = np.array([p.co[:] for p in me.vertices])/MM; bm = bmesh.new(); bm.from_mesh(me)
    print("MEDIDA", o.name, "min", v.min(0).round(2), "max", v.max(0).round(2), "tris", len(me.loop_triangles), "abiertas", sum(not e.is_manifold for e in bm.edges),
          "giro mal", sum(e.is_manifold and not e.is_contiguous for e in bm.edges), "volumen ml", round(bm.calc_volume(signed=True)*1e6, 1)); bm.free()
    bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend"))


if __name__ == "__main__": main()
