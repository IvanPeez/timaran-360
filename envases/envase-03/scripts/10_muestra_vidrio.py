"""Fase 2: muestra de vidrio del corrugado para probar en AR, con unas filas de cuadritos. Sin rosca.
Fotografia el vidrio con refraccion real (Cycles) desde cinco lados y pinta esas imagenes con opacidad en una piel ligera, como en Rassas.
Salen corrugado_muestra.glb y .usdz. Uso: blender -b --factory-startup --python envases/envase-03/scripts/10_muestra_vidrio.py -- --envase envase-03 [--filas 8]"""
import os, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, MM, crudo
import relieve as R
D, H, T = R.D, R.H, R.T
FILAS = int(sys.argv[sys.argv.index("--filas") + 1]) if "--filas" in sys.argv else 8
SAL = ENV / "export" / "muestra"; TX = SAL / "texturas"; TX.mkdir(parents=True, exist_ok=True)
LADO, BLANCO, ESC, MARGEN = 2048, .80, 15.3, 6             # textura (px), luz del fondo claro, px por mm y margen de cada vista
AX, AY, AZ = max(D["ancho"], D["base_ancho"])/2 + .3, max(D["fondo"], D["base_fondo"])/2 + .3, (T + .6)/2
an, al, fo = (int(np.ceil(2*x*ESC)) for x in (AX, AZ, AY)); M = MARGEN; ARR = fo + 3*M
# vista -> derecha, arriba, media caja (u, v), centro en v, sitio en la textura (origen abajo a la izquierda)
VIS = {"frente": ((1, 0, 0), (0, 0, 1), AX, AZ, T/2, (M, ARR)), "atras": ((-1, 0, 0), (0, 0, 1), AX, AZ, T/2, (an + 3*M, ARR)),
       "lado": ((0, 1, 0), (0, 0, 1), AY, AZ, T/2, (2*an + 5*M, ARR)), "arriba": ((1, 0, 0), (0, 1, 0), AX, AY, 0, (M, M)), "base": ((1, 0, 0), (0, -1, 0), AX, AY, 0, (an + 3*M, M))}
assert 2*an + fo + 6*M <= LADO and al + fo + 4*M <= LADO, "las vistas no caben en la textura"


def hornear(o, vistas=tuple(VIS), cristal=None, techo=(.16, .17, .19)):
    """cristal: material que se fotografia; sin el, vidrio neutro."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try: p.compute_device_type = t; p.get_devices()
        except TypeError: continue
        if any(x.type == t for x in p.devices):
            for x in p.devices: x.use = x.type == t
            sc.cycles.device = "GPU"; break
    c = sc.cycles; c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces, c.glossy_bounces = 128, True, 24, 24, 8
    sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "RGB"; sc.render.resolution_percentage = 100
    mt = bpy.data.materials.new("vidrio_real"); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); g, s = nt.nodes.new("ShaderNodeBsdfGlass"), nt.nodes.new("ShaderNodeOutputMaterial")
    g.inputs["Roughness"].default_value = 0; g.inputs["IOR"].default_value = 1.5; g.inputs["Color"].default_value = (.988, .993, .992, 1); nt.links.new(g.outputs[0], s.inputs["Surface"]); o.data.materials.clear(); o.data.materials.append(cristal or mt)
    # claro a la altura de los ojos y hacia abajo, cuarto oscuro hacia arriba: de ahi salen los filos oscuros del vidrio grueso
    w = bpy.data.worlds.new("horno"); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes.new, nt.links.new
    tc, sep, mr, ra = (N("ShaderNode" + x) for x in ("TexCoord", "SeparateXYZ", "MapRange", "ValToRGB")); mr.inputs[1].default_value = -1
    L(tc.outputs["Generated"], sep.inputs[0]); L(sep.outputs["Z"], mr.inputs[0]); L(mr.outputs[0], ra.inputs[0]); L(ra.outputs[0], nt.nodes["Background"].inputs[0])
    e = ra.color_ramp.elements; e[0].position, e[0].color = .52, (BLANCO,)*3 + (1,); e[1].position, e[1].color = .78, (*techo, 1)
    for a in np.pi/4 + np.arange(4)*np.pi/2:
        l = bpy.data.lights.new("foco", "AREA"); l.size, l.energy = .06, 1.4; q = bpy.data.objects.new("foco", l); sc.collection.objects.link(q)
        q.location = (.35*np.cos(a), .35*np.sin(a), .40); q.rotation_euler = (Vector((0, 0, .05)) - q.location).to_track_quat("-Z", "Y").to_euler(); q.visible_camera = False
    w2 = bpy.data.worlds.new("claro"); w2.use_nodes = True; w2.node_tree.nodes["Background"].inputs[0].default_value = (BLANCO,)*3 + (1,)      # arriba y abajo: fondo claro parejo
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type, cd.clip_start, cd.sensor_fit = "ORTHO", .001, "VERTICAL"
    out = {}
    for n in vistas:
        r, u, a, b, cv, _ = VIS[n]; plano = n in ("arriba", "base"); sc.world = w2 if plano else w; r, u = Vector(r), Vector(u); at = r.cross(u); cd.ortho_scale = 2*b*MM
        cam.matrix_world = Matrix.Translation(u*cv*MM + at*.3 + (Vector((0, 0, T/2*MM)) if plano else Vector())) @ Matrix((r, u, at)).transposed().to_4x4()
        W_, H_ = int(np.ceil(2*a*ESC)), int(np.ceil(2*b*ESC)); sc.render.resolution_x, sc.render.resolution_y = W_, H_; f = TX / f"tmp_{os.getpid()}.exr"; sc.render.filepath = str(f); bpy.ops.render.render(write_still=True)
        i = bpy.data.images.load(str(f), check_existing=False); px = np.empty(W_*H_*4, np.float32); i.pixels.foreach_get(px); bpy.data.images.remove(i); out[n] = px.reshape(H_, W_, 4)[..., :3]; f.unlink()
    return out


def srgb(c): return np.where(c <= .0031308, c*12.92, 1.055*np.clip(c, 1e-9, None)**(1/2.4) - .055)


def lineal(c): return np.where(c <= .04045, c/12.92, ((np.clip(c, 0, None) + .055)/1.055)**2.4)


def pintar(nombre, fotos, mezcla, fuerza, tinte=(.84, .89, .90)):
    """mezcla: 0 = el visor mezcla en sRGB (navegador), 1 = en luz lineal (iPhone)."""
    X = np.zeros((LADO, LADO, 4), np.float32); X[..., :3] = .8; tinte = np.array(tinte)
    for n, c in fotos.items():
        t = np.clip(srgb(np.clip(c, 0, None))/srgb(np.array(BLANCO)), 0, 1)**fuerza; t = lineal(t) if mezcla else t
        a = np.clip(1 - t.min(-1), 0, .92)[..., None]; col = np.clip((t - (1 - a))/np.maximum(a, 1e-3), 0, 1); col = srgb(col) if mezcla else col
        piso = .07; A = piso + a*(1 - piso); C = (tinte*piso + col*a*(1 - piso))/A        # velo minimo: sin el, el vidrio limpio no refleja nada
        br = np.clip((srgb(np.clip(c, 0, 1.3)).max(-1) - srgb(np.array(BLANCO)) - .02)/.08, 0, 1)[..., None]*.85
        A2 = br + A*(1 - br); C = (br + C*A*(1 - br))/A2; q = np.pad(np.concatenate([C, A2], -1), ((M,)*2, (M,)*2, (0, 0)), "edge"); x, y = VIS[n][5]; X[y - M:y - M + q.shape[0], x - M:x - M + q.shape[1]] = q
    i = bpy.data.images.new(nombre, LADO, LADO, alpha=True); i.alpha_mode = "CHANNEL_PACKED"; i.pixels.foreach_set(np.round(np.clip(X, 0, 1)*63).astype(np.float32).ravel()/63)
    i.filepath_raw = str(TX / f"{nombre}.png"); i.file_format = "PNG"; i.save(); r = bpy.data.images.load(i.filepath_raw); r.alpha_mode = "CHANNEL_PACKED"; return r


def proyectar(o):
    """Cada cara toma la vista hacia la que mira; los cuadritos y su trasluz, siempre la de frente."""
    me = o.data; uv = me.uv_layers.new(name="UVMap").data
    for f in me.polygons:
        n, a, c = f.normal, np.abs(f.normal), f.center/MM; alto = -(D["fondo"] + (D["base_fondo"] - D["fondo"])*(1 - c[2]/H))/2 + R.SAL + .06      # hasta aqui llegan la cara delantera y el trasluz
        if c[2] < H and c[1] < alto and (a[1] > .5 or abs(c[0]) < crudo("cuadritos_columnas")[2] + 1.2 and crudo("cuadritos_filas")[2] - 1.2 < c[2] < crudo("cuadritos_filas")[1] + 1.2): k = "frente"
        else: k = "lado" if a[0] > a[1] and a[0] > a[2] else ("frente" if n[1] < 0 else "atras") if a[1] > a[2] else "arriba" if n[2] > 0 else "base"
        r, u, h, v, cv, (x, y) = VIS[k]
        for l in f.loop_indices: p = np.array(me.vertices[me.loops[l].vertex_index].co)/MM; uv[l].uv = ((x + (p @ r + h)*ESC)/LADO, (y + (p @ u - cv + v)*ESC)/LADO)


def saliente(o):
    """Cuanto sobresale cada cara grande sobre su plano liso (rayos en rejilla), para comprobar que solo hay relieve delante."""
    out = []
    for s, base in ((-1, R.SAL), (1, 0)):
        h = []
        for z in np.arange(5, H - 4, .5):
            m = (D["fondo"] + (D["base_fondo"] - D["fondo"])*(1 - z/H))/2 - base
            for x in np.arange(-20, 20.1, .5): ok, p, _, _ = o.ray_cast(Vector((x, s*60, z))*MM, Vector((0, -s, 0))); h.append(s*p[1]/MM - m if ok else -99)
        out += ["delante" if s < 0 else "detras", round(float(min(h)), 2), "a", round(float(max(h)), 2)]
    return out


def material(n, img):
    mt = bpy.data.materials.new(n); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes["Principled BSDF"]; mt.use_backface_culling = True; b.inputs["Roughness"].default_value = .04; b.inputs["IOR"].default_value = 1.5
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"]); mt.surface_render_method = "BLENDED"; return mt


def exportar(objs, f):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    if f.suffix == ".glb": bpy.ops.export_scene.gltf(filepath=str(f), use_selection=True, export_yup=True)
    else: bpy.ops.wm.usd_export(filepath=str(f), selected_objects_only=True, export_materials=True, generate_preview_surface=True, convert_orientation=True, convert_world_material=False, export_lights=False, export_cameras=False, export_global_forward_selection="NEGATIVE_Z", export_global_up_selection="Y")
    print("OK", f.name, round(f.stat().st_size/1e6, 2), "MB")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
    real, c0, c1 = R.real(FILAS); print("CAPACIDAD ml hasta el hombro", round(c0, 1), "hasta el borde", round(c1, 1), "dato", crudo("capacidad_ml")); print("VIDRIO ml y aristas abiertas", *np.round(R.volumen(real), 1))
    if "--solo-malla" in sys.argv: print("RELIEVE mm", *saliente(real)); bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "muestra_vidrio.blend")); return
    fotos = hornear(real); real.name = "vidrio_real"; real.hide_render = True
    liso = R.real(0)[0]; fotos["atras"] = hornear(liso, ("atras",))["atras"]; bpy.data.objects.remove(liso)          # la cara trasera es lisa: su foto va sin cuadritos
    p, q = R.piel(FILAS), R.al_trasluz(FILAS); print("RELIEVE mm", *saliente(p)); proyectar(p); proyectar(q); bpy.ops.object.select_all(action="DESELECT")
    p.select_set(True); q.select_set(True); bpy.context.view_layer.objects.active = q; bpy.ops.object.join(); p = q      # el trasluz va primero: asi se dibuja detras de la cara trasera
    p.name = p.data.name = "vidrio"; v = np.array([x.co[:] for x in p.data.vertices])/MM
    print("PIEL min", v.min(0).round(2), "max", v.max(0).round(2), "tris", sum(len(f.vertices) - 2 for f in p.data.polygons), "abiertas", R.volumen(p)[1])
    for var, mez, fz, ext in (("android", 0, 1., "glb"), ("ios", 1, 1.15, "usdz")):
        p.data.materials.clear(); p.data.materials.append(material(f"vidrio_{var}", pintar(f"vidrio_{var}", fotos, mez, fz))); exportar([p], SAL / f"corrugado_muestra.{ext}")
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "muestra_vidrio.blend"))


if __name__ == "__main__": main()
