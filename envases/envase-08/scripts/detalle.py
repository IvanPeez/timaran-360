"""Piezas del Ibiza con todo el detalle: cuerpo con su pared, valvula con estrias y boquilla, tubo y tapa hueca. Usa las medidas de medidas.json."""
import bpy
import numpy as np
import piezas as P
from piezas import R, D, MM, crudo

arco = R.si.arco


def aros(nombre, anillos, n, gris):
    """Solido por aros de n puntos. Cada aro es (radios, alturas), numeros o listas; se cierra abajo y arriba."""
    g = np.linspace(0, 2*np.pi, n, endpoint=False); v = np.concatenate([np.column_stack([r*np.cos(g), r*np.sin(g), np.broadcast_to(z, n)]) for r, z in ((np.broadcast_to(r, n), z) for r, z in anillos)]); m = len(anillos)
    c = [(a*n + j, a*n + (j + 1) % n, (a + 1)*n + (j + 1) % n, (a + 1)*n + j) for a in range(m - 1) for j in range(n)]
    return R.malla(nombre, v, c + [tuple(range(n - 1, -1, -1)), tuple(range((m - 1)*n, m*n))], gris)


def cuerpo():
    """Pared cerrada: por fuera la silueta, por dentro la misma metida el grosor. El piso sube en el centro y se apoya en un aro."""
    e, k = D["cuerpo_pared"], D["cuello_interior_diametro"]/2; piso = [tuple(q) for q in crudo("fondo_perfil")]; z0 = piso[0][1]
    dentro = [q for q in P.adentro(e) if q[1] > z0 + .3 and q[0] > k]
    fuera = [q for q in R.si.cuerpo(D)]; debajo = [(0, piso[-1][1] - e)] + [(r, z - e) for r, z in piso[::-1][1:] if z - e > .5]     # cara de abajo del piso, hasta el aro de apoyo
    p = debajo + [(piso[1][0] + .6, 0)] + fuera + [(k, D["alto_hombro"]), (k, D["alto_hombro"] - e)] + dentro[::-1] + piso
    return R.objeto("cuerpo", p, .4, 128)


def rosca(lados=8):
    n0, h = crudo("rosca_estrias"); n = int(n0)*lados; g = np.linspace(0, 2*np.pi, n, endpoint=False); rel = (1 - np.cos(int(n0)*g))/2     # 0 en la cresta, 1 en el valle
    H, F, V, a, t, c = D["alto_hombro"], D["valvula_diametro"]/2, D["rosca_diametro"]/2, D["falda_alto"], D["rosca_alto"], 1.2
    q = [(F - .3, H), (F, H + .3), (F, H + a*.65), (F - .25, H + a*.8), (V, H + a), (V - h*rel, H + a + .5)]
    q += [(r - h*rel*(1 - .5*i/5), z) for i, (r, z) in enumerate(arco(V - c, H + t - c, c, c, 0, 90, 6))]; q += [(V - c - .9 - h*rel*.3, H + t), (V - c - 1.6, H + t)]
    return aros("rosca", q, n, .7)


def banda():
    H, t = D["alto_hombro"], D["rosca_alto"]; B, q, c = D["banda_diametro"]/2, D["banda_alto"], .5; pie, zc, sale = crudo("banda_pie"); z = H + t
    p = [(pie/2, z - .5), (pie/2, z), (B + .15, z + zc - .7)] + arco(B, z + zc, sale + .1, .45, -70, 70, 6) + [(B, z + zc + .7)] + arco(B - c, H + q - c, c, c, 0, 90, 5) + [(D["boton_diametro"]/2 - .2, H + q)]
    return R.objeto("banda", p, .7, 96)


def boton(n=128):
    H, T, s, c, d = D["alto_hombro"], D["boton_diametro"]/2, D["valvula_alto"], .7, D["boton_hundido"]; g = np.linspace(0, 2*np.pi, n, endpoint=False)
    techo = lambda r: H + s - d*(1 - (r*np.cos(g)/T)**2)                # canal para el dedo, de adelante hacia atras
    q = [(T + .1, H + D["banda_alto"] - .5), (T + .1, H + D["banda_alto"] + .2), (T, H + s - 3)] + [(T - c + c*np.cos(a), techo(T) - c + c*np.sin(a)) for a in np.radians(np.linspace(0, 90, 6))] + [(T*k, techo(T*k)) for k in (.75, .5, .25, .04)]
    o = aros("boton", q, n, .7); dia, z, h1, h2, ag = crudo("boquilla"); z = H + s - z
    corta(o, disco(dia/2, z, T - h1, T + 2)); q = disco(dia/2 - .25, z, T - h1 - 1, T - h2); corta(q, disco(ag/2, z, T - h2 - .6, T + 1)); q.name = q.data.name = "boquilla"; R.suave(q.data); R.suave(o.data); return [o, q]


def disco(r, z, y0, y1, n=48):
    """Cilindro acostado hacia el frente, entre las distancias y0 y y1 del eje."""
    g = np.linspace(0, 2*np.pi, n, endpoint=False); v = np.concatenate([np.column_stack([r*np.cos(g), np.full(n, -y), z + r*np.sin(g)]) for y in (y0, y1)])
    return R.malla("disco", v, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2*n))], .7)


def corta(o, k):
    m = o.modifiers.new("b", "BOOLEAN"); m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", k; bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(k)


def tubo():
    """Tubo flexible hueco y la funda gruesa que lo sujeta."""
    (df, zf), q = crudo("tubo_funda"), P.eje_tubo(); piso = max(z for _, z in crudo("fondo_perfil")); r = D["tubo_diametro"]/2
    q = [(0, 0, D["alto_hombro"])] + [p for p in q if p[2] < zf]; q.insert(1, (q[1][0]*.15, 0, zf)); q[-1] = (q[-1][0], 0, max(q[-1][2], piso + r + .3)); e = R.fino(q, 8)
    a = R.barrer("tubo", e, r, .7, 20); k = R.barrer("hueco", [(2*np.array(e[-2]) - e[-6]).tolist() if i < 0 else e[i] for i in range(4, len(e))] + [(2*np.array(e[-1]) - e[-3]).tolist()], r*.62, .7, 16); corta(a, k); R.suave(a.data)
    return [a, R.objeto("funda", arco(df/2 - .3, zf + .3, .3, .3, -90, 0, 4) + [(df/2 + .25, D["alto_hombro"] + 1)], .7, 48)]


def tapa():
    T = D["alto_total_con_tapa"]; z, h, t, b, p, k = T - D["tapa_alto"], D["tapa_hueco_diametro"]/2, T - D["tapa_techo"], D["tapa_boca_diametro"]/2, D["apoyo_z"], D["tapa_boca_canto"]; a = D["tapa_ancho_inferior"]/2
    f = [(0, t)] + [(r, y) for r, y in arco(h - 1.2, t - .8, .8, .8, 90, 0, 6)] + [(h, p + .3), (h + .3, p), (b - .2, p), (b, p - .2)] + arco(b + k, z + k, k, k, 180, 270, 5) + arco(a - k, z + k, k, k, 270, 360, 5)
    return R.objeto("tapa", f + [(r, z + y) for r, y in R.si.tapa_suelta(D)[1:]] + [(0, T)], .8, 128)


def todo(): return [cuerpo(), rosca(), banda(), *boton(), *tubo(), tapa()]


def unir(objs, nombre):
    """Junta piezas del mismo material en un objeto, sin fundir sus mallas."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); objs[0].name = objs[0].data.name = nombre; return objs[0]
