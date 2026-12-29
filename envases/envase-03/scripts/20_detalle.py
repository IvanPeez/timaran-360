"""Fase 3 del corrugado: vidrio completo con todos los cuadritos, rosca, base gruesa con su rebaje y hueco interior. Una sola pieza: no lleva tapa, valvula ni tubo.
Uso: blender -b --factory-startup --python envases/envase-03/scripts/20_detalle.py -- --envase envase-03"""
import sys
from pathlib import Path
import bpy, bmesh
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, MM, crudo
import relieve as R, silueta as si
F, D, H, T = R.F, R.D, R.H, R.T
LADOS, PASO_Z, INTERMEDIOS, AROS = 192, .1, 12, 14             # densidad de malla (no son medidas): vueltas del cuello, puntos por cara y aros de los fondos


def fondo(aro, sube, z, borde=1.):
    """Aros que cierran una seccion hacia su centro. Pasan de la planta rectangular a un ovalo y suben 'sube' mm con transicion suave desde 'borde'."""
    p = aro[:, :2]; c = p.mean(0); q = p - c; a, b = abs(q).max(0); e = q/(((abs(q[:, :1])/a)**4 + (abs(q[:, 1:])/b)**4)**.25); out = []
    for t in np.cos(np.linspace(0, np.pi/2, AROS + 1))[1:-1]:
        w = np.clip((1 - t)/.12, 0, 1); s = np.clip((borde - t)/borde, 0, 1); s = s*s*(3 - 2*s) if borde == 1 else np.clip(s/.18, 0, 1)**2*(3 - 2*np.clip(s/.18, 0, 1))
        out.append(np.column_stack([c + t*(q*(1 - w) + e*w), np.full(len(p), z + sube*s)]))
    return out


def bloque(d, dy, z0, abajo, arriba, nombre):
    """Como relieve.bloque, con el piso y el techo arqueados. abajo: (sube, borde); arriba: cuanto sube."""
    z = si.alturas(d, F.CANTO); a = [np.column_stack([s := si.seccion(k, d, F.ESQUINA, INTERMEDIOS), np.full(len(s), k)]) + [0, dy, z0] for k in z]
    return F.objeto(nombre, *F.anillos(fondo(a[0], *abajo[:1], a[0][0, 2], abajo[1])[::-1] + a + (fondo(a[-1], arriba, a[-1][0, 2]) if arriba else [])), .55)


def cavidad():
    (a, f), (ab, fb), (r, ca, cb) = (crudo("cavidad_" + k) for k in ("arriba", "abajo", "radios")); b = crudo("pared_base"); piso, techo = crudo("cavidad_domos")
    return bloque({"ancho": a, "fondo": f, "base_ancho": ab, "base_fondo": fb, "esquina_radio": r, "canto_alto_radio": ca, "canto_bajo_radio": cb, "alto_total": H - crudo("pared_alta") - b, "boquilla_alto": 0}, R.SAL/2, b, (piso, 1.), techo, "cavidad")


def cuello(lados=LADOS, paso=PASO_Z):
    """Cuello con la rosca como relieve: en cada punto, lo que sobresalga mas entre las vueltas y el anillo."""
    r0, rb, b = D["boquilla_diametro"]/2, crudo("cuello_base_radio"), crudo("boquilla_bisel"); P = np.array(crudo("rosca_recorrido"), float); h, w, fin = crudo("rosca_perfil"); za = crudo("anillo_z")
    g = np.linspace(0, 360, lados, endpoint=False); q = np.linspace(0, np.pi/2, 5)
    z = np.concatenate([np.arange(H - 2, T - b, paso), T - b + b*np.sin(q)]); base = np.concatenate([np.full(len(z) - 5, r0), r0 - b + b*np.cos(q)]); s = np.clip((z - (za - w))/w, 0, 1); base = np.where(z < za, rb + (r0 - rb)*s*s*(3 - 2*s), base)
    # recorrido suave entre los puntos leidos
    k = np.arange(P[0, 0], P[-1, 0] + 1, 2.); alt = np.interp(k, P[:, 0], P[:, 1]); n = 31; alt = np.convolve(np.pad(alt, n//2, "reflect", reflect_type="odd"), np.ones(n)/n, "valid")
    lomo = lambda d: h*np.clip(1 - (d/w)**2, 0, 1)**1.15; sale = np.tile(lomo(z - za)[:, None], (1, lados))
    for v in range(0, int(P[-1, 0]//360) + 1):
        t = g + 360*v; ok = (t >= P[0, 0]) & (t <= P[-1, 0]); f = np.clip(np.minimum(t - P[0, 0], P[-1, 0] - t)/fin, 0, 1)**.5*ok; sale = np.maximum(sale, lomo(z[:, None] - np.interp(t, k, alt))*f)
    a = np.radians(g); R_ = base[:, None] + sale; return F.objeto("cuello", *F.anillos([np.column_stack([r*np.cos(a), r*np.sin(a), np.full(lados, zz)]) for r, zz in zip(R_, z)]), .55)


def exterior(filas=None, lados=4, vueltas=LADOS, paso=PASO_Z):
    """filas de cuadritos (todas si no se dice) y densidad de la malla."""
    filas = crudo("cuadritos_filas")[0] if filas is None else filas
    d = {**D, "fondo": D["fondo"] - R.SAL, "base_fondo": D["base_fondo"] - R.SAL}; borde, hondo = crudo("huella")
    o = bloque(d, R.SAL/2, 0, (hondo, borde), 0, "vidrio"); F.boole(o, cuello(vueltas, paso), "UNION")
    if filas: F.boole(o, R.cuadritos(filas, lados), "UNION")
    return o


def vidrio(filas=None):
    o, k = exterior(filas), cavidad(); c0 = R.volumen(k)[0]; F.boole(k, R.boca(H - crudo("pared_alta") - 1), "UNION"); c1 = R.volumen(k)[0] - np.pi*(crudo("boca_radio") + crudo("boquilla_bisel"))**2/1000
    F.boole(o, k, "DIFFERENCE"); o.name = o.data.name = "vidrio"; return o, c0, c1


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
    o, c0, c1 = vidrio(); me = o.data; bm = bmesh.new(); bm.from_mesh(me); v = np.array([p.co[:] for p in me.vertices])/MM; me.calc_loop_triangles()
    print("CAPACIDAD ml hasta el hombro", round(c0, 1), "hasta el borde", round(c1, 1), "dato", crudo("capacidad_ml"))
    print("MEDIDA min", v.min(0).round(2), "max", v.max(0).round(2), "tris", len(me.loop_triangles), "abiertas", sum(not e.is_manifold for e in bm.edges), "giro mal", sum(e.is_manifold and not e.is_contiguous for e in bm.edges), "vidrio ml", round(bm.calc_volume(signed=True)*1e6, 1)); bm.free()
    bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend"))


if __name__ == "__main__": main()
