"""Piezas del Ibiza para el celular. El cuerpo es de pared delgada: una sola malla con cuatro capas transparentes en orden de dibujo
(pared de atras, disco de la base, pared interior clara y pared de afuera), pintadas con una textura que cambia solo a lo alto."""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM, crudo
import redondo as R

SAL = ENV / "export" / "muestra"; TX = SAL / "texturas"
D, MAT = R.numeros(), json.loads((ENV / "materiales.json").read_text(encoding="utf-8"))
AL, COL, SEG = 1024, 16, 96                                            # textura: alto y ancho de cada columna (px); lados de la malla
ORDEN = ("atras", "fondo", "claro", "afuera")
srgb = lambda c: np.where(c <= .0031308, c*12.92, 1.055*np.clip(c, 1e-9, None)**(1/2.4) - .055)
lineal = lambda c: np.where(c <= .04045, c/12.92, ((np.clip(c, 0, None) + .055)/1.055)**2.4)


def afuera(): return [(0, 0)] + [(r, z) for r, z in R.si.cuerpo(D)] + [(D["rosca_diametro"]/2 - 1, D["alto_hombro"])]


def adentro(e):
    """Perfil de afuera metido e mm hacia dentro, siguiendo su normal."""
    p = np.array(afuera()); p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]]; t = np.gradient(p, axis=0); n = np.column_stack([-t[:, 1], t[:, 0]])/np.linalg.norm(t, axis=1)[:, None]
    q = p + n*e; q[0], q[-1] = (0, e), (p[-1][0], p[-1][1] - e); q[:, 0] = np.maximum(q[:, 0], 0); q[:, 1] = np.clip(q[:, 1], e, D["alto_hombro"] - e); return [tuple(x) for x in q]


def perfiles():
    e = D["cuerpo_pared"]; z0 = D["base_curva_alto"]*.55
    return {"atras": adentro(.1)[::-1],     # a ras de la de afuera: el borde queda con toda su opacidad
             "fondo": [tuple(q) for q in crudo("fondo_perfil")], "claro": [(r, z) for r, z in adentro(e + .5) if z0 < z < D["apoyo_z"] - 2], "afuera": afuera()}


def largo(p): s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(p), axis=0), axis=1))]); return s/s[-1]


def cuerpo():
    V, F, U = [], [], []
    for i, n in enumerate(ORDEN):
        p = perfiles()[n]; v, c = R.girar(p, SEG, False); s = np.repeat(largo(p), [1 if r < 1e-6 else SEG for r, _ in p]); k = len(V)
        V += v; F += [tuple(k + x for x in f) for f in c]; U += [((i + .5)/len(ORDEN), (.5 + t*(AL - 1))/AL) for t in s]
    o = R.malla("cuerpo", V, F, .5); uv = o.data.uv_layers.new(name="UVMap").data
    for l in o.data.loops: uv[l.index].uv = U[l.vertex_index]
    return o


def color_capas(v, ios):
    """Capas que imitan la luz que deja pasar un color (paso y paso_disco), y el tono del tubo visto tras la pared de adelante.
    Una capa alfa tapa igual los tres canales: se busca la opacidad que menos se aparta del filtro real en fondos de medios a claros,
    igualando el color en un fondo claro. El navegador mezcla en sRGB y el iPhone en luz lineal, asi que cada uno lleva su cuenta."""
    G, W = np.array([.45, .65, .8, .9])[:, None], np.array([.5, 1, 1.5, 1.5])[:, None]; va, ve = (lineal, srgb) if ios else ((lambda x: x), (lambda x: x)); g0 = va(np.array(.75))
    def ajustar(T):
        q, m, mejor = srgb(np.array(T)[None]*lineal(G)), va(srgb(np.array(T)*lineal(np.array(.75)))), None
        for k in np.linspace(1 - MAT["opacidad_max"][ios], .95, 187):
            o = np.clip(m - k*g0, 0, 1 - k); e = float((W*(ve(k*va(G) + o) - q)**2).sum()/W.sum()/3)**.5
            if mejor is None or e < mejor[0]: mejor = (e, k, o)
        return mejor
    e, k, o = ajustar(v["paso"]); c = .06*(1 - k); p = k/(1 - c); a, at = 1 - p**.35, 1 - p**.65      # la pared de adelante tapa menos, para que el tubo se vea
    claro = 1 - (1 - o/(1 - k))*.5; C = np.clip((o - (1 - a)*c*claro)/(at*(1 - a)*(1 - c) + a), 0, 1)
    e2, kd, od = ajustar(v["paso_disco"]); b = float(np.clip(1 - kd/((1 - a)*(1 - at)), .3, .95)); F = np.clip((od - a*C - (1 - a)*(1 - b)*at*C)/((1 - a)*b), 0, 1)
    t = np.array(MAT["tubo"][0])/255; T = np.clip((va(srgb(lineal(t)*np.array(v["paso"])**.75*(.6 + .25*(1 - k)))) - a*C)/(1 - a), .01, 1)
    print("CAPAS", v["nombre"], "iPhone" if ios else "Android", "opacidad", round(1 - k, 2), "atras y adelante", round(at, 2), round(a, 2), "disco", round(b, 2), "error", round(e, 3), round(e2, 3)); q = lambda x: (ve(x)*255).round().tolist()
    return {"atras": (q(C), at), "fondo": (q(F), b), "claro": (q(claro), c), "afuera": (q(C), a), "tubo": q(T)}


def textura(ios, capas=None, nombre="cuerpo"):
    X = np.zeros((AL, COL*len(ORDEN), 4), np.float32); H, za, zb = D["alto_hombro"], D["apoyo_z"], D["anillo_z"]; f = MAT["refuerzo"]; blanco, luz = MAT["brillo"]
    for i, n in enumerate(ORDEN):
        p = np.array(perfiles()[n]); t = (np.arange(AL))/(AL - 1); s = largo(p); r, z = np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1]); c, a = (capas or MAT["capas"])[n]
        C, A = np.tile(np.array(c)/255, (AL, 1)), np.full(AL, float(a))
        if n in ("atras", "afuera"):
            sube = lambda x: np.clip(x, 0, 1)**2*(3 - 2*np.clip(x, 0, 1))
            base = sube(1 - z/(D["base_curva_alto"]*.45))*(f["base"] if not capas else f["base"]*.6 if n == "afuera" else 0); A2 = A + base + f["hombro"]*(z > H - .3) + f["ranura"]*np.exp(-((z - (za + zb)/2)/.9)**2)*(r > D["valvula_diametro"]/2)
            if capas: C = (C*(A2 - base)[:, None] + np.array(capas["fondo"][0])/255*base[:, None])/A2[:, None]     # el borde de la base toma el tono del disco
            A = np.minimum(A2, .97)
        if n == "fondo": A = np.clip(A + f.get("relieve", 0)*(np.abs(np.gradient(z, r + np.arange(AL)*-1e-9)) > .5), 0, 1)     # las pendientes del relieve se ven mas oscuras
        if n == "afuera":                                              # lineas de luz del aro y del escalon, como en las fotos
            b = luz*(np.exp(-((z - (H - 1.0))/.28)**2)*(r > D["anillo_diametro"]/2 - 1.2) + .7*np.exp(-((z - (za - .8))/.28)**2)*(r > D["cuello_diametro"]/2)); b = np.clip(b*(.6 if ios and capas else 1), 0, 1)
            A2 = b + A*(1 - b); C = (np.array(blanco)/255*b[:, None] + C*(A*(1 - b))[:, None])/A2[:, None]; A = A2
        if ios and not capas:                                                        # el iPhone mezcla en luz lineal: misma apariencia sobre un fondo claro y uno medio
            g = np.array([.82, .45]); q = [lineal(x*(1 - A[:, None]) + C*A[:, None]) for x in g]; k = (q[0] - q[1]).mean(1)/(lineal(g[0]) - lineal(g[1])); A3 = np.clip(1 - k, .01, 1)
            C = srgb(np.clip((q[0] - lineal(g[0])*(1 - A3)[:, None])/A3[:, None], 0, 1)); A = A3
        X[:, i*COL:(i + 1)*COL] = np.concatenate([C, A[:, None]], 1)[:, None]
    n = nombre + ("_ios" if ios else "_android"); TX.mkdir(parents=True, exist_ok=True); m = bpy.data.images.new(n, COL*len(ORDEN), AL, alpha=True); m.alpha_mode = "CHANNEL_PACKED"; m.pixels.foreach_set(X.ravel()); m.filepath_raw = str(TX / f"{n}.png"); m.file_format = "PNG"; m.save()
    m = bpy.data.images.load(m.filepath_raw); m.alpha_mode = "CHANNEL_PACKED"; return m


def material(n, color, rug, img=None, ior=1.5):
    mt = bpy.data.materials.new(n); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes["Principled BSDF"]; mt.use_backface_culling = True; b.inputs["Roughness"].default_value = rug; b.inputs["IOR"].default_value = ior
    if img: mt.surface_render_method = "BLENDED"; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    else: b.inputs["Base Color"].default_value = (*lineal(np.array(color)/255), 1)
    return mt


def vestir(o, mt): o.data.materials.clear(); o.data.materials.append(mt); return o


def eje_tubo():
    """Pasa los puntos leidos en la foto a mm: corta el rayo de la camara con el plano y = 0."""
    c = json.loads((ENV / "camaras.json").read_text(encoding="utf-8"))["frente"]; o = np.array(c["pos_mm"]); out = []
    for x, y in crudo("tubo_px"):
        d = np.array(c["frente"])*c["focal_px"] + np.array(c["derecha"])*(x*.8 - 450) + np.array(c["arriba"])*(800 - y*.8); q = o - d*o[1]/d[1]; out.append((q[0], 0, max(q[2], D["fondo_z"] + 1)))
    return out


def tubo():
    (df, zf), q = crudo("tubo_funda"), eje_tubo(); x = q[0][0]; q = [(0, 0, D["alto_hombro"])] + [p for p in q if p[2] < zf]; q.insert(1, (x*.15, 0, zf)); q[-1] = (q[-1][0], 0, max(q[-1][2], max(z for _, z in crudo("fondo_perfil")) + D["tubo_diametro"]/2 + .3)); print("TUBO mm", np.round(q, 1).tolist())
    a = R.barrer("tubo", R.fino(q, 6), D["tubo_diametro"]/2, .7, 12); b = R.objeto("funda", [(df/2, zf), (df/2, D["alto_hombro"])], .7, 24); return [a, b]


def exportar(objs, f):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    if f.suffix == ".glb": bpy.ops.export_scene.gltf(filepath=str(f), use_selection=True, export_yup=True)
    else: bpy.ops.wm.usd_export(filepath=str(f), selected_objects_only=True, export_materials=True, generate_preview_surface=True, convert_orientation=True, convert_world_material=False, export_lights=False, export_cameras=False, export_global_forward_selection="NEGATIVE_Z", export_global_up_selection="Y")
    print("OK", f.name, round(f.stat().st_size/1e6, 2), "MB")
