"""Vidrio de los envases redondos: solido con su hueco, fotografia con refraccion real y piel ligera pintada con esa imagen."""
import os
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from comun import ENV, MM, crudo
import redondo as R

SAL = ENV / "export" / "muestra"; TX = SAL / "texturas"
LADO, BLANCO, M, NIVELES, TONO = 2048, .80, 6, 63, .3                    # textura (px), luz de fondo, margen, niveles y color que se conserva
CONTORNO = .35, .80                                                    # coseno con el eje de la foto: donde esta oscuro y donde ya es claro
FILO = 1.8, .55                                                        # filo de la base: alto (mm) y cuanto oscurece; sin el, se pierde sobre un fondo claro
VELO, TINTE = .22, (.25, .38, .44)                                    # tinte parejo de la pared de afuera: es lo que se ve en el borde
VELO_IOS, REFLEJO_IOS = .30, .62                                       # el iPhone mezcla en luz lineal: mas velo oscuro y menos claro para verse igual
REFLEJO = (13.8, .09), (14.8, .08)                        # paredes interiores claras: radio para un vidrio de 15,5 (la refraccion acerca el hueco al borde) y opacidad. Aclaran el centro y dejan el borde oscuro
D = R.numeros(); AX, H = D["vidrio_diametro"]/2 + .3, D["alto_vidrio"]; ESC = min(24.5, (LADO - 2*M - 1)/(H + .6), (LADO - 4*M - 2)/(4*AX))     # px por mm: lo que quepa
AN, AL = int(np.ceil(2*AX*ESC)), int(np.ceil((H + .6)*ESC))
VIS = {"frente": ((1, 0, 0), (0, 0, 1), AX, (H + .6)/2, H/2, (M, M)), "base": ((1, 0, 0), (0, -1, 0), AX, AX, 0, (AN + 3*M, M)),
       "fondo": ((1, 0, 0), (0, 1, 0), AX, AX, 0, (AN + 3*M, AN + 3*M)), "estrias": (None, None, None, None, None, (AN + 3*M, 2*AN + 5*M))}
PAREJO = .8                                                            # mm en que la pared pasa del dibujo del piso o del hombro al color parejo
CLARO, FUERZA, VELO_DENTRO = 1.0, .8, .25                              # estrias: luz media y contraste; y cuanto del tinte de la pared llevan las piezas de adentro
ABANICO = {"gajos": 16, "estrecho": 1, "rayos": None, "fondo": 0, **getattr(R.si, "ABANICO", {})}     # dibujo de la base; cada envase puede cambiarlo en silueta.py
LENTE, GAJOS = 1.42, ABANICO["gajos"]                                                # el vidrio curvo agranda lo de adentro; gajos en que se repite el dibujo de las estrias   # derecha, arriba, media caja, centro, sitio
assert AL + 2*M <= LADO and 2*AN + 4*M <= LADO, "las vistas no caben en la textura"


def hueco():
    """Perfil del hueco: piso que sube en el centro, paredes rectas y techo redondeado hasta la boca."""
    r, b, t = D["cavidad_radio"], D["pared_base"], H - D["pared_alta"]; ca, cb = crudo("cavidad_cantos"); h, rm = crudo("cavidad_monte"); br = D["boca_radio"]
    p = [(x, b + h*np.cos(np.pi/2*min(x/rm, 1))**2) for x in np.linspace(0, r - ca, 16)]
    return p + R.si.arco(r - ca, b + ca, ca, ca, -90, 0, 9)[1:] + R.si.arco(r - cb, t - cb, cb, cb, 0, 90, 7) + [(br, t), (br, H + 1)]


def volumen(o): b = bmesh.new(); b.from_mesh(o.data); r = b.calc_volume(signed=True)*1e6, sum(not e.is_manifold for e in b.edges); b.free(); return r


def hoyo():
    """Hoyo de abajo de la base, con sus estrias: se resta del vidrio."""
    p, (n, h, r0, r1) = crudo("hoyo_perfil"), crudo("hoyo_estrias"); n = int(n); g = np.linspace(0, 2*np.pi, n*8, endpoint=False); rel = 1 - abs(np.sin(n*g/2)); m = len(g)
    q = [(p[0][0], -1)] + [tuple(x) for x in R.fino(p, 4)]; v, c = [], []
    for r, z in q[:-1]: w = np.clip((r - r0)/(r1 - r0), 0, 1); x = r - h*w*rel; v += list(zip(x*np.cos(g), x*np.sin(g), [z]*m))
    v.append((0, 0, q[-1][1])); k = len(q) - 1
    for a in range(k - 1): c += [(a*m + j, a*m + (j + 1) % m, (a + 1)*m + (j + 1) % m, (a + 1)*m + j) for j in range(m)]
    c += [((k - 1)*m + j, (k - 1)*m + (j + 1) % m, len(v) - 1) for j in range(m)] + [tuple(range(m - 1, -1, -1))]
    me = bpy.data.meshes.new("hoyo"); me.from_pydata((np.array(v)*MM).tolist(), [], c); o = bpy.data.objects.new("hoyo", me); bpy.context.collection.objects.link(o); return o


def restar(o, k):
    m = o.modifiers.new("b", "BOOLEAN"); m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", k
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(k)


def real(detalle=False):
    """Vidrio macizo con su hueco, el que se fotografia, y la capacidad en ml hasta el hombro. Con detalle lleva el hoyo de la base."""
    o, k = R.objeto("vidrio_real", R.si.vidrio(D), .55), R.objeto("hueco", hueco(), .55); c = volumen(k)[0] - np.pi*D["boca_radio"]**2/1000
    restar(o, k)
    if detalle: restar(o, hoyo())
    R.suave(o.data); return o, c


def cristal():
    mt = bpy.data.materials.new("vidrio_real"); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); g, s = nt.nodes.new("ShaderNodeBsdfGlass"), nt.nodes.new("ShaderNodeOutputMaterial")
    g.inputs["Roughness"].default_value = 0; g.inputs["IOR"].default_value = 1.5; g.inputs["Color"].default_value = (1, 1, 1, 1); nt.links.new(g.outputs[0], s.inputs["Surface"]); return mt


def gpu():
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try: p.compute_device_type = t; p.get_devices()
        except TypeError: continue
        if any(x.type == t for x in p.devices):
            for x in p.devices: x.use = x.type == t
            sc.cycles.device = "GPU"; return


def hornear(o, mt=None, vistas=("frente", "base"), anillos=False):
    """Fotos planas del vidrio, de frente, por la base y, si se pide, del piso visto desde dentro del hueco. Claro detras y oscuro hacia los lados, como en las fotos."""
    TX.mkdir(parents=True, exist_ok=True); gpu(); sc = bpy.context.scene; c = sc.cycles; c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces, c.glossy_bounces = 128, True, 24, 24, 8
    r = sc.render; r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_mode = "RGBA"; r.film_transparent = True; r.resolution_percentage = 100; o.data.materials.clear(); o.data.materials.append(mt or cristal())
    w = bpy.data.worlds.new("horno"); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes.new, nt.links.new
    tc, eje, ra = (N("ShaderNode" + x) for x in ("TexCoord", "VectorMath", "ValToRGB")); eje.operation = "DOT_PRODUCT"
    L(tc.outputs["Generated"], eje.inputs[0]); L(eje.outputs["Value"], ra.inputs[0]); L(ra.outputs[0], nt.nodes["Background"].inputs[0])
    e = ra.color_ramp.elements; e[0].position, e[0].color = CONTORNO[0], (.26, .27, .285, 1); e[1].position, e[1].color = CONTORNO[1], (BLANCO,)*3 + (1,)
    for a in np.pi/4 + np.arange(4)*np.pi/2:
        l = bpy.data.lights.new("foco", "AREA"); l.size, l.energy = .06, 1.4; q = bpy.data.objects.new("foco", l); sc.collection.objects.link(q)
        q.location = (.35*np.cos(a), .35*np.sin(a), .40); q.rotation_euler = (Vector((0, 0, .05)) - q.location).to_track_quat("-Z", "Y").to_euler(); q.visible_camera = False
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type, cd.clip_start, cd.sensor_fit = "ORTHO", .001, "VERTICAL"; out = {}
    for n in vistas:
        d, u, a, b, cv, _ = VIS[n]; d, u = Vector(d), Vector(u); at = d.cross(u); eje.inputs[1].default_value = -at; cd.ortho_scale = 2*b*MM
        cam.matrix_world = Matrix.Translation(u*cv*MM + at*(H*MM*.7 if n == "fondo" else .3)) @ Matrix((d, u, at)).transposed().to_4x4(); W_, H_ = int(np.ceil(2*a*ESC)), int(np.ceil(2*b*ESC)); r.resolution_x, r.resolution_y = W_, H_
        f = TX / f"tmp_{os.getpid()}.exr"; r.filepath = str(f); bpy.ops.render.render(write_still=True); i = bpy.data.images.load(str(f), check_existing=False); px = np.empty(W_*H_*4, np.float32); i.pixels.foreach_get(px)
        bpy.data.images.remove(i); f.unlink(); px = px.reshape(H_, W_, 4); q = px[..., :3] + BLANCO*(1 - px[..., 3:]); out[n] = (q + q[:, ::-1])/2     # simetrica: las cuatro caras empalman sin corte
    k, z = out["frente"], np.arange(out["frente"].shape[0])/ESC - .3; k *= (1 - FILO[1]*np.clip(1 - z/FILO[0], 0, 1)**1.5)[:, None, None]
    ca, cb = crudo("cavidad_cantos"); z0, z1 = D["pared_base"] + ca, H - D["pared_alta"] - cb; w = np.clip(np.minimum(z - z0, z1 - z)/PAREJO, 0, 1)[:, None, None]; x = abs(np.arange(k.shape[1])/ESC - AX) < D["vidrio_diametro"]*.35
    k += (k[:, x].mean(1, keepdims=True) - k)*w; 
    if anillos: k += (k[:, abs(np.arange(k.shape[1])/ESC - AX) < D["vidrio_diametro"]*.1].mean(1, keepdims=True) - k)*(1 - w)     # hombro y piso tambien parejos en toda la vuelta
    for q in [q for q in bpy.data.objects if q.name.startswith("foco")]: bpy.data.objects.remove(q)
    return out                                                         # entre el piso y el hombro la pared queda pareja a lo ancho: sin rayas verticales


def srgb(c): return np.where(c <= .0031308, c*12.92, 1.055*np.clip(c, 1e-9, None)**(1/2.4) - .055)
def lineal(c): return np.where(c <= .04045, c/12.92, ((np.clip(c, 0, None) + .055)/1.055)**2.4)


def pintar(nombre, fotos, mezcla, fuerza, tinte=TINTE):
    """Convierte cada foto en color y opacidad. mezcla: 0 = el visor mezcla en sRGB (navegador), 1 = en luz lineal (iPhone)."""
    X = np.zeros((LADO, LADO, 4), np.float32); X[..., :3] = .8; tinte = np.array(tinte)
    for n, c in fotos.items():
        g = (c @ np.array([.2126, .7152, .0722], np.float32))[..., None]; c = g + (c - g)*TONO
        t = np.clip(srgb(np.clip(c, 0, None))/srgb(np.array(BLANCO)), 0, 1)**fuerza; t = lineal(t) if mezcla else t
        a = np.clip(1 - t.min(-1), 0, .92)[..., None]; col = np.clip((t - (1 - a))/np.maximum(a, 1e-3), 0, 1); col = srgb(col) if mezcla else col
        piso = (VELO_IOS if mezcla else VELO)*(VELO_DENTRO if n in ("fondo", "estrias") else 1); A = piso + a*(1 - piso); C = (tinte*piso + col*a*(1 - piso))/A
        br = np.clip((srgb(np.clip(c, 0, 1.3)).max(-1) - srgb(np.array(BLANCO)) - .02)/.08, 0, 1)[..., None]*.85
        A2 = br + A*(1 - br); C = (br + C*A*(1 - br))/A2; q = np.pad(np.concatenate([C, A2], -1), ((M,)*2, (M,)*2, (0, 0)), "edge"); x, y = VIS[n][5]; X[y - M:y - M + q.shape[0], x - M:x - M + q.shape[1]] = q
    X = np.round(np.clip(X, 0, 1)*NIVELES)/NIVELES
    i = bpy.data.images.new(nombre, LADO, LADO, alpha=True); i.alpha_mode = "CHANNEL_PACKED"; i.pixels.foreach_set(X.astype(np.float32).ravel())
    i.filepath_raw = str(TX / f"{nombre}.png"); i.file_format = "PNG"; i.save(); r = bpy.data.images.load(i.filepath_raw); r.alpha_mode = "CHANNEL_PACKED"; return r


def piel(seg=96):
    """Cara de afuera, pintada con la foto de frente en cuatro lados."""
    o = R.objeto("vidrio", R.si.vidrio(D, 5), .55, seg); me = o.data; uv = me.uv_layers.new(name="UVMap").data
    for f in me.polygons:
        n = f.normal; base = n.z < -.7071; r, u, a, b, cv, (x, y) = VIS["base" if base else "frente"]; q = np.round((np.arctan2(n.y, n.x) + np.pi/2)/(np.pi/2) - 1e-4)*np.pi/2; e = np.array((np.cos(q), np.sin(q), 0))
        for l in f.loop_indices: p = np.array(me.vertices[me.loops[l].vertex_index].co)/MM; uv[l].uv = ((x + ((p @ r if base else p @ e) + a)*ESC)/LADO, (y + (p @ u - cv + b)*ESC)/LADO)
    return o


def franja(frente):
    """Trozo central de la foto de frente con el hoyo: es el dibujo que se repite en cada gajo del cono."""
    s = D["vidrio_diametro"]/2*np.sin(np.pi/GAJOS)/ABANICO["estrecho"]; a, b = int((AX - s)*ESC), int((AX + s)*ESC); c = frente[int(.3*ESC):int((crudo("hoyo_perfil")[-1][1] + .3)*ESC), a:b]; z = np.arange(len(c))/ESC
    c = c/(1 - FILO[1]*np.clip(1 - z/FILO[0], 0, 1)**1.5)[:, None, None]
    if ABANICO["rayos"]:                                               # rayos rectos con el dibujo medio de las estrias, sin los arcos que se repetirian arriba
        z0, z1, arriba, propio = ABANICO["rayos"]; f = c.mean(1, keepdims=True); q = (c/f)[(z > z0) & (z < z1)].mean(0, keepdims=True); k = 1 - (1 - arriba)*np.clip((z - z1)/(z[-1] - z1), 0, 1)
        c = f*(1 + (q - 1)*(k*(1 + propio))[:, None, None] + propio*(c/f - q)*np.clip((z1 - z)/z0, 0, 1)[:, None, None])
    m = c.mean((1, 2), keepdims=True); return np.clip(BLANCO*(CLARO + FUERZA*(c/m - 1)), .2, 1.3).astype(np.float32)


def emparejar(c, k):
    """Acerca el dibujo del piso a su promedio por aros: k = 0 lo deja igual, 1 lo deja parejo en toda la vuelta."""
    y, x = np.indices(c.shape[:2]); r = np.hypot(x - (c.shape[1] - 1)/2, y - (c.shape[0] - 1)/2).astype(int).ravel(); n = np.maximum(np.bincount(r), 1)
    m = np.stack([np.bincount(r, c[..., i].ravel())/n for i in range(3)], -1)[r].reshape(c.shape); return (c + (m - c)*k).astype(np.float32)


def estrias(foto, seg=GAJOS*round(128/GAJOS)):
    """Cono de la base, agrandado como se ve a traves del vidrio: el abanico se nota desde cualquier lado."""
    p = [(min(r*LENTE, D["vidrio_diametro"]/2 - .8), max(z, .15)) for r, z in R.fino(crudo("hoyo_perfil"), 2)]; p = p[:-1] + [(0, p[-1][1])]
    o = R.objeto("estrias", p, .5, seg, False); me = o.data; uv = me.uv_layers.new(name="UVMap").data; x, y = VIS["estrias"][5]; al, an = foto.shape[:2]; paso = 2*np.pi/GAJOS
    for f in me.polygons:
        c = np.array(f.center); g = np.floor(np.arctan2(c[1], c[0])/paso)
        for l in f.loop_indices:
            q = np.array(me.vertices[me.loops[l].vertex_index].co)/MM; t = np.arctan2(q[1], q[0])/paso - g if np.hypot(*q[:2]) > .01 else .5; t = t - GAJOS*np.round((t - .5)/GAJOS)
            uv[l].uv = ((x + np.clip(t, 0, 1)*(an - 1) + .5)/LADO, (y + np.clip(q[2]*ESC, .5, al - .5))/LADO)
    return o


def fondo(seg=64):
    """Piso del hueco visto desde arriba, con el dibujo del hoyo de la base."""
    p = [q for q in hueco() if q[1] <= D["pared_base"] + max(crudo("cavidad_monte")[0], crudo("cavidad_cantos")[0]*.6) and q[0] <= D["cavidad_radio"]]; o = R.objeto("fondo", p, .5, seg, False); me = o.data; uv = me.uv_layers.new(name="UVMap").data; _, _, a, b, _, (x, y) = VIS["fondo"]
    if me.polygons[0].normal.z < 0: me.flip_normals()
    for l in me.loops: q = np.array(me.vertices[l.vertex_index].co)/MM; uv[l.index].uv = ((x + (q[0] + a)*ESC)/LADO, (y + (q[1] + b)*ESC)/LADO)
    return o


def reflejos(seg=96):
    """Paredes interiores lisas que aclaran el centro. Entre ellas y la de afuera queda el borde oscuro."""
    out = []; z0, z1 = D["pared_base"], H - D["pared_alta"]
    for i, (r, _) in enumerate(REFLEJO):
        r *= D["vidrio_diametro"]/31; o = R.objeto(f"reflejo_{i}", [(r, z0), (r, z1)], .5, seg, False); o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", np.full(2*len(o.data.loops), .5, np.float32)); out.append(o)
    return out


def vestir_reflejos(objs, ios):
    """La opacidad va en una imagen pequena: el USDZ de Blender guarda como opaco un material con la opacidad en un numero."""
    for i, (o, (_, alfa)) in enumerate(zip(objs, REFLEJO)):
        n = f"reflejo_{i}_{'ios' if ios else 'android'}"; m = bpy.data.images.new(n, 8, 8, alpha=True); m.alpha_mode = "CHANNEL_PACKED"; m.pixels.foreach_set(np.tile(np.float32([1, 1, 1, alfa*(REFLEJO_IOS if ios else 1)]), 64)); m.filepath_raw = str(TX / f"{n}.png"); m.file_format = "PNG"; m.save()
        m = bpy.data.images.load(m.filepath_raw); m.alpha_mode = "CHANNEL_PACKED"; o.data.materials.clear(); o.data.materials.append(material(n, m, Roughness=.45, IOR=1.5))


def material(n, img=None, **k):
    mt = bpy.data.materials.new(n); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes["Principled BSDF"]; mt.use_backface_culling = True
    for x, v in k.items(): b.inputs[x.replace("_", " ")].default_value = v
    if img: mt.surface_render_method = "BLENDED"
    if img: t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    return mt


def exportar(objs, f):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    if f.suffix == ".glb": bpy.ops.export_scene.gltf(filepath=str(f), use_selection=True, export_yup=True)
    else: bpy.ops.wm.usd_export(filepath=str(f), selected_objects_only=True, export_materials=True, generate_preview_surface=True, convert_orientation=True, convert_world_material=False, export_lights=False, export_cameras=False, export_global_forward_selection="NEGATIVE_Z", export_global_up_selection="Y")
    print("OK", f.name, round(f.stat().st_size/1e6, 2), "MB")
