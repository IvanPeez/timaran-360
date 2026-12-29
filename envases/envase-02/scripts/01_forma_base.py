"""Fase 1 de Rassas: silueta del vidrio, cuello y tapa con el cordon liso. Sin trenzado, sin remate en S y sin interior.
Uso: blender -b --factory-startup --python envases/envase-02/scripts/01_forma_base.py -- --envase envase-02"""
import sys
from pathlib import Path
import bpy, bmesh
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, MM, _D, crudo
import silueta as si

# Densidad de malla (no son medidas del envase)
CONTORNO, CANTO, LATERAL, ANILLOS, SEG_TAPA, SEG_CORDON, LADOS_CORDON = 180, 5, 4, 10, 96, 72, 12
D = {k: float(crudo(k)) for k in si.CLAVES}


def contorno(D=D):
    """Contorno de frente (x, z) repartido por longitud de arco, y su normal hacia afuera."""
    H = D["alto_vidrio_sin_tapa"]
    z = np.unique(np.concatenate([H/2*(1 - np.cos(np.linspace(0, np.pi, 3000))), si.alturas(D, 400)])); w = si.semiancho(z, D) - D["lateral_abombado"]
    p = np.concatenate([np.column_stack([w, z]), np.column_stack([-w, z])[::-1]]); p = np.concatenate([p, p[:1]])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    q = np.linspace(0, s[-1], 7200, endpoint=False); f = np.column_stack([np.interp(q, s, p[:, k]) for k in (0, 1)])
    t = np.roll(f, -40, 0) - np.roll(f, 40, 0); n = np.column_stack([t[:, 1], -t[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None]
    i = np.arange(CONTORNO)*(7200//CONTORNO)
    return f[i], n[i]


def objeto(nombre, verts, caras, color):
    me = bpy.data.meshes.new(nombre); me.from_pydata((np.asarray(verts)*MM).tolist(), [], caras); me.validate()
    o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    mt = bpy.data.materials.new("gris_" + nombre); mt.use_nodes = True; b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[color]*3, 1); b.inputs["Roughness"].default_value = .5; me.materials.append(mt)
    suave(me); return o


def suave(me): me.shade_smooth(); me.set_sharp_from_angle(angle=np.radians(40))


def anillos(aros, base=0):
    n = len(aros[0]); v = [p for a in aros for p in a]
    c = [(base + i*n + j, base + i*n + (j+1) % n, base + (i+1)*n + (j+1) % n, base + (i+1)*n + j) for i in range(len(aros)-1) for j in range(n)]
    return v, c + [tuple(base + k for k in reversed(range(n))), tuple(base + (len(aros)-1)*n + k for k in range(n))]


def cuerpo(D=D, r=None):
    """Una sola piel: cara trasera, canto redondeado, lateral, canto y cara delantera."""
    P, N = contorno(D); r, H = r or crudo("vidrio_canto_radio"), D["alto_vidrio_sin_tapa"]
    centro = np.array([0, H/2]); mitad = []                                       # del centro de la cara delantera al medio del lateral
    dentro = P - N*r
    for t in np.linspace(0, 1, ANILLOS + 1)[1:]:
        q = centro + (dentro - centro)*t; mitad.append(np.column_stack([q[:, 0], -si.cara(q[:, 0], q[:, 1], D), q[:, 1]]))
    e = si.cara(P[:, 0], P[:, 1], D)
    for a in np.linspace(0, np.pi/2, CANTO + 1)[1:]:
        q = P - N*r*(1 - np.sin(a)); y = e - r*(1 - np.cos(a)); y0 = si.cara(q[:, 0], q[:, 1], D) - r*(1 - np.cos(a))
        mitad.append(np.column_stack([q[:, 0], -(y0 + (y - y0)*np.sin(a)), q[:, 1]]))
    borde = e - r
    for v in np.linspace(1, 0, LATERAL + 1)[1:]:                                  # el lateral se abomba; arriba y abajo queda plano
        q = P + np.column_stack([np.abs(N[:, 0])*N[:, 0], 0*N[:, 0]])*(D["lateral_abombado"]*(1 - v*v)); mitad.append(np.column_stack([q[:, 0], -borde*v, q[:, 1]]))
    otra = [a*np.array([1, -1, 1]) for a in mitad[:-1]][::-1]
    n = CONTORNO; aros = mitad + otra; v = [p for a in aros for p in a]
    c = [(i*n + j, (i+1)*n + j, (i+1)*n + (j+1) % n, i*n + (j+1) % n) for i in range(len(aros)-1) for j in range(n)]
    for i, s in ((0, 1), (len(aros)-1, -1)):                                      # tapa el centro de cada cara
        k = len(v); y = si.cara(0, H/2, D); v.append(np.array([0, -s*y, H/2])); c += [(k, i*n + j, i*n + (j+1) % n)[::s] for j in range(n)]
    return v, c


def circulo(r, z, n=SEG_TAPA):
    g = np.linspace(0, 2*np.pi, n, endpoint=False); return np.column_stack([r*np.cos(g), r*np.sin(g), np.full(n, z)])


def vidrio():
    o = objeto("vidrio", *cuerpo(), .55)
    z1 = crudo("alto_total_con_tapa") - crudo("tapa_alto"); r = crudo("cuello_radio")
    k = objeto("cuello", *anillos([circulo(r, D["alto_vidrio_sin_tapa"] - 4), circulo(r, z1)]), .55)
    b = o.modifiers.new("u", "BOOLEAN"); b.operation, b.solver, b.object = "UNION", "EXACT", k
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    bpy.data.objects.remove(k); suave(me); me.name = "vidrio"; return o


def cordon():
    r0, paso, z0 = crudo("cordon_radio"), crudo("cordon_paso_z"), crudo("cordon_z_inicio"); ex = np.array(crudo("cordon_exterior"), float)
    a, b, rf = crudo("cordon_afina"); t = np.linspace(ex[0, 0], ex[-1, 0], int(SEG_CORDON*(ex[-1, 0] - ex[0, 0])))
    r = r0 + (rf - r0)*np.clip((t - a)/(b - a), 0, 1); z = np.minimum(z0 + paso*t, crudo("alto_total_con_tapa") - r)
    R = np.interp(t, ex[:, 0], ex[:, 1]) - r; g = np.linspace(0, 2*np.pi, LADOS_CORDON, endpoint=False); aros = []
    for ti, ri, zi, Ri in zip(t, r, z, R):
        u = np.array([np.cos(2*np.pi*ti), np.sin(2*np.pi*ti), 0]); aros.append(u*Ri + np.outer(np.cos(g)*ri, u) + np.outer(np.sin(g)*ri, [0, 0, 1]) + [0, 0, zi])
    return [a[::-1] for a in aros]


def tapa():
    z1 = crudo("alto_total_con_tapa"); z0 = z1 - crudo("tapa_alto"); b = crudo("tapa_bisel"); rb, rc = crudo("tapa_radio_inferior"), crudo("tapa_radio_cara"); q = np.linspace(0, np.pi/2, 4)
    perfil = [(rb - b + b*np.sin(t), z0 + b - b*np.cos(t)) for t in q] + [(crudo("tapa_cono_radio_alto"), crudo("tapa_cono_z_alto"))] + [(rc - b + b*np.cos(t), z1 - b + b*np.sin(t)) for t in q]
    v, c = anillos([circulo(r, z) for r, z in perfil]); v2, c2 = anillos(cordon(), len(v))
    return objeto("tapa", v + v2, c + c2, .12)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
    for o in (vidrio(), tapa()):
        me = o.data; me.calc_loop_triangles(); v = np.array([p.co[:] for p in me.vertices])/MM; bm = bmesh.new(); bm.from_mesh(me)
        print("MEDIDA", o.name, "min", v.min(0).round(2), "max", v.max(0).round(2), "tris", len(me.loop_triangles), "abiertas", sum(not e.is_manifold for e in bm.edges),
              "giro mal", sum(e.is_manifold and not e.is_contiguous for e in bm.edges), "volumen ml", round(bm.calc_volume(signed=True)*1e6, 1)); bm.free()
        if o.name == "vidrio":
            k = (abs(v[:, 2] - D["lado_z_maximo"]) < 3) & (abs(v[:, 0]) > crudo("ancho_maximo")/2 - 3); print("FONDO en el borde lateral", round(2*abs(v[k, 1]).max(), 1), "| maximo al centro", round(2*abs(v[:, 1]).max(), 1), "(medida", crudo("fondo_maximo"), ")")
    bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend"))


if __name__ == "__main__": main()
