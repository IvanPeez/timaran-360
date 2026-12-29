"""Fase 3 de Rassas: vidrio con interior y huella, tapa con cordon trenzado y remate en S, valvula y tubo.
Uso: blender -b --factory-startup --python envases/envase-02/scripts/20_detalle.py -- --envase envase-02"""
import sys
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils.bvhtree import BVHTree
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, MM, crudo
from interior import F, D, H, ZC, cavidad, boole, volumen

HOLGURA = .05                                               # separacion entre piezas, para que no se solapen caras
MUESTRAS, LADOS = 12, 40                                     # puntos por rombo y alrededor del cordon (densidad, no medidas)
ARCO = 360                                                  # grados del cordon que se modelan, centrados hacia afuera (la version ligera omite lo que toca la tapa)


def curva(P, n):
    """Catmull-Rom centripeta por los puntos P, remuestreada a n puntos por longitud de arco."""
    P = np.asarray(P, float); P = np.vstack([2*P[0] - P[1], P, 2*P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        p = P[i-1:i+3]; t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)**.5)]); x = np.linspace(t[1], t[2], 40, endpoint=False)[:, None]
        a = [(t[k+1] - x)/(t[k+1] - t[k])*p[k] + (x - t[k])/(t[k+1] - t[k])*p[k+1] for k in range(3)]
        b = [(t[k+2] - x)/(t[k+2] - t[k])*a[k] + (x - t[k])/(t[k+2] - t[k])*a[k+1] for k in range(2)]
        out.append((t[2] - x)/(t[2] - t[1])*b[0] + (x - t[1])/(t[2] - t[1])*b[1])
    q = np.vstack(out + [P[-2:-1]]); s = largo(q); return np.column_stack([np.interp(np.linspace(0, s[-1], n), s, q[:, k]) for k in range(q.shape[1])])


def largo(q): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])


def cono(z):
    z0, z1, r0, r1 = ZC, crudo("tapa_cono_z_alto"), crudo("tapa_radio_inferior"), crudo("tapa_cono_radio_alto"); return r0 + (r1 - r0)*(np.asarray(z) - z0)/(z1 - z0)


def eje_cordon():
    """Eje y radio del cordon: de la punta de la S a la cara superior, en una sola curva."""
    S = np.array(crudo("remate_s"), float)[::-1]; rs = np.array(crudo("remate_radio"), float); emp = crudo("remate_empalme")
    a = np.radians(S[:, 0]); apoyo = lambda z, r: cono(z) + r*.55
    f = largo(np.column_stack([a*14, S[:, 1]])); f = 1 - f/f[-1]; r = np.interp(f, rs[:, 0], rs[:, 1]); Rs = apoyo(S[:, 1], r)
    r0, paso, z0 = crudo("cordon_radio"), crudo("cordon_paso_z"), crudo("cordon_z_inicio"); ex = np.array(crudo("cordon_exterior"), float); ta, tb, rf = crudo("cordon_afina")
    t = np.arange(.12, ex[-1, 0], 1/24); rt = np.where(t < ta, np.interp(t, [0, emp], [rs[0, 1], r0]), r0 + (rf - r0)*np.clip((t - ta)/(tb - ta), 0, 1))
    zt = np.minimum(z0 + paso*t, crudo("alto_total_con_tapa") - rt); Rt = np.interp(t, ex[:, 0], ex[:, 1]) - rt
    w = np.clip(t/emp, 0, 1); Rt = Rt*w + apoyo(zt, rt)*(1 - w)
    A, Z, R, q = (np.concatenate(x) for x in ((a, 2*np.pi*t), (S[:, 1], zt), (Rs, Rt), (r, rt)))
    p = np.column_stack([R*np.cos(A), R*np.sin(A), Z, q]); n = int(largo(p[:, :3])[-1]*1.02/crudo("trenza_paso")*MUESTRAS); return curva(p, n)


def cordon():
    """Barre el eje con dos familias de hebras cruzadas: el relieve es la mas alta de las dos en cada punto."""
    p = eje_cordon(); c, r = p[:, :3], p[:, 3]; r0 = crudo("cordon_radio"); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    U = c*[1, 1, 0]; U /= np.linalg.norm(U, axis=1)[:, None]; U -= T*(U*T).sum(1)[:, None]; U /= np.linalg.norm(U, axis=1)[:, None]; V = np.cross(T, U)
    esc = np.maximum(r/r0, .45); ds = np.diff(largo(c), prepend=0); fase = np.cumsum(ds/(crudo("trenza_paso")*esc))        # donde el cordon es mas fino, los rombos son mas chicos
    g = np.linspace(0, 2*np.pi, LADOS, endpoint=False) if ARCO == 360 else np.radians(np.linspace(-ARCO/2, ARCO/2, LADOS)); n = crudo("trenza_rombos"); h = crudo("trenza_relieve"); aros = []
    for k in range(len(c)):
        a, b = (np.cos(np.pi*fase[k] + s*n*g/2)**2 for s in (1, -1))                                                      # n entero: el dibujo cierra al dar la vuelta
        rel = np.clip(np.maximum(a**3, b**3) + .35*(a*b)**2, 0, 1.2); rr = r[k] - h*esc[k]*(1.1 - rel)                 # hebras finas, huecos hondos y un grano en cada cruce
        aros.append(c[k] + np.outer(rr*np.cos(g), U[k]) + np.outer(rr*np.sin(g), V[k]))
    return aros


def pieza(nombre, aros, color): return F.objeto(nombre, *F.anillos(aros), color)


def huella():
    a, b, h = crudo("huella"); g = np.linspace(0, 2*np.pi, 96, endpoint=False); c, s = np.cos(g), np.sin(g); e = 2/5
    q = np.column_stack([a*np.sign(c)*abs(c)**e, b*np.sign(s)*abs(s)**e]); aros = [np.column_stack([q*k, np.full(96, z)]) for z, k in ((-1, 1.0), (h*.4, 1.0), (h, .965))]
    return pieza("huella", aros, .5)


def vidrio():
    o = F.vidrio(); k = cavidad(); cap = volumen(k)[0]; rb = crudo("boca_radio"); zb = H - crudo("pared_alta") - 3
    me = o.data
    for v in me.vertices:
        if v.co.z > (ZC - .01)*MM: v.co.z = (ZC - HOLGURA)*MM
    bo = pieza("boca", [F.circulo(rb, zb), F.circulo(rb, ZC + 1)], .5); boole(k, bo, "UNION"); boole(o, k, "DIFFERENCE"); boole(o, huella(), "DIFFERENCE"); o.data.name = "vidrio"; return o, cap


def tapa():
    z1 = crudo("alto_total_con_tapa"); b, rb, rc = crudo("tapa_bisel"), crudo("tapa_radio_inferior"), crudo("tapa_radio_cara"); q = np.linspace(0, np.pi/2, 5)
    perfil = [(rb - b + b*np.sin(t), ZC + b - b*np.cos(t)) for t in q] + [(crudo("tapa_cono_radio_alto"), crudo("tapa_cono_z_alto"))] + [(rc - b + b*np.cos(t), z1 - b + b*np.sin(t)) for t in q]
    v, c = F.anillos([F.circulo(r, z) for r, z in perfil]); v2, c2 = F.anillos(cordon(), len(v)); o = F.objeto("tapa", v + v2, c + c2, .12)
    for e in o.data.edges:
        if e.vertices[0] >= len(v): e.use_edge_sharp = False                                                             # el trenzado va todo suavizado
    return o


def valvula(): return pieza("valvula", [F.circulo(r, z, 40) for r, z in crudo("valvula_perfil")], .5)


def tubo():
    c = curva(crudo("tubo_recorrido"), 48); r = crudo("tubo_diametro")/2; T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    U = np.cross(T, [0, 1, 0]); U /= np.linalg.norm(U, axis=1)[:, None]; V = np.cross(T, U); g = np.linspace(0, 2*np.pi, 14, endpoint=False)
    return pieza("tubo", [p + np.outer(r*np.cos(g), u) + np.outer(r*np.sin(g), v) for p, u, v in zip(c, U, V)], .7)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
    v, cap = vidrio(); ob = [v, tapa(), valvula(), tubo()]; A = {}
    print("CAPACIDAD ml", round(cap, 1), "dato", crudo("capacidad_ml"))
    for o in ob:
        me = o.data; bm = bmesh.new(); bm.from_mesh(me)
        if o.name == "vidrio": bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6); bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); F.suave(me)
        if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(me); F.suave(me)
        c = np.array([p.co[:] for p in me.vertices])/MM; me.calc_loop_triangles()
        print("MEDIDA", o.name, "min", c.min(0).round(2), "max", c.max(0).round(2), "tris", len(me.loop_triangles), "abiertas", sum(not e.is_manifold for e in bm.edges), "giro mal", sum(e.is_manifold and not e.is_contiguous for e in bm.edges), "volumen ml", round(bm.calc_volume(signed=True)*1e6, 1))
        A[o.name] = BVHTree.FromBMesh(bm); bm.free()
    for a, b in (("vidrio", "tapa"), ("vidrio", "valvula"), ("vidrio", "tubo"), ("tapa", "valvula")): print("CRUCE", a, b, len(A[a].overlap(A[b])))
    bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend"))


if __name__ == "__main__": main()
