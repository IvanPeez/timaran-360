"""Fase 2: muestra de vidrio (4 filas de puntas) en dos variantes, android (GLB) e ios (USDZ).
Uso: blender -b --factory-startup --python scripts/10_muestra_vidrio.py"""
import sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import RAIZ, MM, m, crudo

FILAS, COLUMNAS, TEX = 4, 24, 1024
VARIANTES = 3   # dibujos distintos por faceta, para que no se repita en columnas vecinas
LISA, TRASERA, INTERIOR = 4*VARIANTES, 4*VARIANTES + 1, 4*VARIANTES + 2
BANDAS = 4*VARIANTES + 3   # u de la textura: facetas (inf, der, sup, izq) por variante, y luego lisa, trasera, interior
SAL, TX = RAIZ / "export" / "muestra", RAIZ / "export" / "muestra" / "texturas"
TX.mkdir(parents=True, exist_ok=True)
PASO, PUNTA, N = m("puntas_paso"), m("saliente_puntas"), crudo("exponente_planta")
A, B = m("ancho_maximo")/2 - PUNTA, m("fondo_maximo")/2 - PUNTA
CANTO = m("base_radio_canto")
ALTO = FILAS*PASO + 2*CANTO
# Colores sRGB leidos de las fotos: arriba, medio, abajo
ARRIBA, MEDIO, ABAJO = np.array([62, 56, 226])/255, np.array([146, 146, 238])/255, np.array([246, 247, 253])/255


def degradado(v):
    """v: 0 abajo, 1 arriba. Transparente en el tercio inferior."""
    t = np.clip((v - .22)/.78, 0, 1)[..., None]
    t = t*t*(3 - 2*t)
    return np.where(t < .5, ABAJO + (MEDIO - ABAJO)*t*2, MEDIO + (ARRIBA - MEDIO)*(t*2 - 1))


def seccion(a, b, n, cuantos):
    t = np.linspace(0, 2*np.pi, 20001)
    f = lambda q: np.column_stack([a*np.sign(np.cos(q))*abs(np.cos(q))**(2/n), b*np.sign(np.sin(q))*abs(np.sin(q))**(2/n)])
    p = f(t)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    return f(np.interp(np.linspace(0, s[-1], cuantos, endpoint=False), s, t))


def exterior():
    """Triangulos con uv: u = banda de la faceta (lisa, sup, inf, izq, der), v = altura."""
    s = seccion(A, B, N, COLUMNAS*2)
    s = np.roll(s, 1, 0)
    esquina, medio = s[0::2], s[1::2]
    tg = np.roll(esquina, -1, 0) - esquina
    nor = np.column_stack([tg[:, 1], -tg[:, 0]])
    nor /= np.linalg.norm(nor, axis=1)[:, None]
    tris, uvs = [], []

    def cara(ps, banda, us):
        tris.append([tuple(map(float, p)) for p in ps])
        uvs.append([((banda + .06 + .88*u)/BANDAS, .01 + .98*p[2]/ALTO) for u, p in zip(us, ps)])
    P = lambda xy, z: np.array([xy[0], xy[1], z])
    red = 1 - CANTO/B
    for j in range(COLUMNAS):
        a, b = esquina[j], esquina[(j+1) % COLUMNAS]
        for i in range(FILAS):
            z0, z1 = CANTO + i*PASO, CANTO + (i+1)*PASO
            ap = P(medio[j] + nor[j]*PUNTA, (z0+z1)/2)
            q = [P(a, z0), P(b, z0), P(b, z1), P(a, z1)]
            for k in range(4):
                # sup/inf: u recorre la base; izq/der: u va de la base a la punta. Asi v siempre es la altura.
                cara((q[k], q[(k+1) % 4], ap), 4*((j + 2*i) % VARIANTES) + k, (0, 1, .5) if k % 2 == 0 else (0, 0, 1))
        for z, zc, inv in ((CANTO, 0, False), (ALTO - CANTO, ALTO, True)):
            q = [P(a, z), P(b, z), P(b*red, zc), P(a*red, zc)]
            c = np.array([0, 0, zc])
            for t in ((q[0], q[2], q[1]), (q[0], q[3], q[2]), (q[3], c, q[2])):
                cara(t[::-1] if inv else t, LISA, (.5, .5, .5))
    return tris, uvs


def interior():
    g, fondo = m("vidrio_grosor_pared"), m("vidrio_grosor_base")
    s = seccion(A - g, B - g, N, 64)
    z0, z1 = fondo, ALTO - g
    tris, uvs = [], []
    for j in range(64):
        a, b = s[j], s[(j+1) % 64]
        q = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
        for k, t in enumerate(((q[0], q[2], q[1]), (q[0], q[3], q[2]), (q[0], q[1], (0, 0, z0)), (q[3], (0, 0, z1), q[2]))):
            tris.append([tuple(map(float, p)) for p in t])
            uvs.append([((INTERIOR + .06 + .88*(0 if p[0] == p[1] == 0 else 1 if k == 2 else .5))/BANDAS, .01 + .98*p[2]/ALTO) for p in t])
    return tris, uvs


def malla(nombre, geo, mat):
    tris, uvs = geo
    v, c = [], []
    for t in tris:
        c.append(range(len(v), len(v) + 3)); v += t          # caras sueltas: facetas planas y capas independientes
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v, [], c)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.array(uvs, np.float32).ravel())
    me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(o)
    return o


def textura(nombre, rgb, alfa=None):
    h, w = rgb.shape[:2]
    px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1)
    if alfa is not None: px[..., 3] = np.clip(alfa, 0, 1)
    i = bpy.data.images.new(nombre, w, h, alpha=alfa is not None)
    i.alpha_mode = "CHANNEL_PACKED"
    i.pixels = px.ravel(); i.filepath_raw = str(TX / f"{nombre}.png"); i.file_format = "PNG"; i.save()
    r = bpy.data.images.load(str(TX / f"{nombre}.png")); r.alpha_mode = "CHANNEL_PACKED"
    return r


def material(nombre, img, **kw):
    mt = bpy.data.materials.new(nombre)
    mt.use_nodes = True
    nt = mt.node_tree
    bs = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = img
    nt.links.new(ti.outputs["Color"], bs.inputs["Base Color"])
    if kw.pop("alfa", False):
        nt.links.new(ti.outputs["Alpha"], bs.inputs["Alpha"])
        mt.surface_render_method = "BLENDED"
    for k, v in kw.items():
        bs.inputs[k.replace("_", " ")].default_value = v
    mt.use_backface_culling = True
    return mt


def capas():
    """Una sola malla con los triangulos de atras hacia adelante: cara trasera vista por dentro, interior y exterior.
    Asi el orden de transparencias es estable desde cualquier angulo."""
    et, eu = exterior()
    it, iu = interior()
    r = [[((TRASERA + (x*BANDAS) % 1)/BANDAS, y) for x, y in u[::-1]] for u in eu]
    return [t[::-1] for t in et] + it + et, r + iu + eu


def ondas(x, y, semilla, frec):
    """Ruido suave: suma de ondas con direcciones y fases al azar (repetible)."""
    r = np.random.default_rng(semilla)
    n = np.zeros_like(x)
    for _ in range(7):
        a, k, f = r.uniform(0, 2*np.pi), frec*r.uniform(.5, 1.4), r.uniform(0, 2*np.pi)
        n += np.cos(2*np.pi*k*(x*np.cos(a) + y*np.sin(a)) + f)
    return n/2.6


def pintar(nombre, fuerza, opacidad):
    """Color y opacidad: aristas, luces, manchas y destellos que imitan la refraccion del vidrio tallado."""
    v = (np.arange(TEX) + .5)/TEX
    col = degradado(v)
    ancho = TEX*2
    u = (np.arange(ancho) + .5)/ancho*BANDAS
    banda, f = u.astype(int), np.clip((u % 1 - .06)/.88, 0, 1)
    z = (v - .01)/.98*ALTO
    g = np.clip(((z - CANTO)/PASO) % 1, 0, 1)[:, None]                 # altura dentro de la fila
    fila = np.clip(((z - CANTO)//PASO).astype(int), 0, FILAS - 1)
    F, G = np.broadcast_arrays(f[None], g)
    luz, filo, mancha = (np.zeros((TEX, ancho)) for _ in range(3))
    linea = lambda d, w: np.exp(-(d/w)**2)
    for b in range(4*VARIANTES):
        k, c = b % 4, banda == b
        x, y = F[:, c], G[:, c]
        prof = {0: y*2, 2: (1 - y)*2, 1: x, 3: x}[k]                   # 0 en la ranura, 1 en la punta
        lado = np.abs((x if k % 2 == 0 else y) - .5)*2                 # 0 al centro, 1 en la arista si prof = 0
        arista = np.maximum(1 - prof - lado, 0)
        tono = {0: -.05, 1: -.16, 2: .10, 3: .06}[k]
        for i in range(FILAS):
            r = fila == i
            sem = 100*b + i
            n1, n2 = ondas(x[r], y[r], sem, 1.1), ondas(x[r], y[r], sem + 7, 1.9)
            dentro = np.clip(arista[r]/.10, 0, 1)*np.clip(prof[r]/.12, 0, 1)
            t = tono + .16*np.tanh(2*n1)
            m1 = np.clip((n2 - .35)*5, 0, 1)*dentro
            d = linea(n2 + .25, .10)*np.clip(n1*3, 0, 1)*dentro*.75
            fl = .75*linea(arista[r], .045) + .45*linea(prof[r], .06) + .5*linea(1 - prof[r], .10) + d
            for M, val in ((luz, t), (mancha, m1), (filo, fl)):
                T = M[r]; T[:, c] = val; M[r] = T
    c = banda == TRASERA
    filo[:, c] = .22*(linea(G[:, c], .05) + linea(1 - G[:, c], .05) + linea(F[:, c], .05))
    luz[:, c] = -.10*np.sign(G[:, c] - .5)
    c = banda == INTERIOR
    filo[:, c] = .7*linea(1 - F[:, c], .08)
    filo, luz, mancha = filo*fuerza, luz*fuerza, mancha*fuerza
    satur = (np.linalg.norm(col - ABAJO, axis=1)/np.linalg.norm(ARRIBA - ABAJO))[:, None]
    oscuro = np.array([.16, .16, .50])*(.55 + .45*satur[..., None]) + (1 - satur[..., None])*np.array([.22, .22, .16])
    C = np.repeat(col[:, None], ancho, 1)*(1 + np.minimum(luz, 0))[..., None]
    C = C + (oscuro - C)*(mancha*.62)[..., None]
    C = C + (1 - C)*np.clip(np.maximum(luz, 0) + filo, 0, 1)[..., None]
    base = np.select([banda == TRASERA, banda == INTERIOR], [.5, .2], 1.)[None]
    al = opacidad*(.12 + .50*satur)*base + np.abs(luz)*.45 + mancha*.34 + np.clip(filo, 0, 1)*.75
    return textura(nombre, C, np.clip(al, .03, .96))


def exportar(objs, nombre, tipo):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    if tipo == "glb":
        bpy.ops.export_scene.gltf(filepath=str(SAL / f"{nombre}.glb"), use_selection=True, export_yup=True)
    else:
        bpy.ops.wm.usd_export(filepath=str(SAL / f"{nombre}.usdz"), selected_objects_only=True, export_materials=True,
                              generate_preview_surface=True, convert_orientation=True,
                              export_global_forward_selection="Z", export_global_up_selection="Y")


bpy.ops.wm.read_factory_settings(use_empty=True)
u_ = bpy.context.scene.unit_settings
u_.system, u_.scale_length = "METRIC", 1
geo = capas()
# Android: reflejos reales del entorno, pintado suave. iPhone: mas pintado y mas opaco.
ma = material("vidrio_android", pintar("android_color_opacidad", .85, 1.0), alfa=True, Roughness=.03, IOR=1.5)
mi = material("vidrio_ios", pintar("ios_color_opacidad", 1.0, 1.15), alfa=True, Roughness=.06, IOR=1.5)
and_, ios = [malla("muestra_android", geo, ma)], [malla("muestra_ios", geo, mi)]
exportar(and_, "muestra_android", "glb")
exportar(ios, "muestra_ios", "usdz")
import bmesh
for o in and_ + ios:
    bm = bmesh.new(); bm.from_mesh(o.data)
    print("MEDIDA", o.name, (np.array(o.dimensions)/MM).round(1), "tris", len(o.data.polygons),
          "area_nula", sum(f.calc_area() < 1e-12 for f in bm.faces))
bpy.ops.wm.save_as_mainfile(filepath=str(RAIZ / "blender" / "muestra_vidrio.blend"))
