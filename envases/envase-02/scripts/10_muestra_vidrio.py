"""Fase 2: muestra de vidrio transparente para probar en AR. Sin detalle: tapa lisa y sin valvula ni tubo.
Fotografia el vidrio con refraccion real (Cycles) y pinta esa imagen con opacidad en una piel ligera.
Salen muestra_android.glb y muestra_ios.usdz. La refraccion en vivo (KHR_transmission) se descarto: el visor no ve lo que hay detras y el vidrio sale blanco.
Uso: blender -b --factory-startup --python envases/envase-02/scripts/10_muestra_vidrio.py -- --envase envase-02"""
import os, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, MM, crudo
from interior import F, cavidad, boole, volumen

SAL = ENV / "export" / "muestra"; TX = SAL / "texturas"; TX.mkdir(parents=True, exist_ok=True)
LADO, BLANCO, ESC, MARGEN = 2048, .80, 14.6, 6             # textura (px), luz del fondo claro, px por mm y margen de cada vista
D = F.D; H, ZC = D["alto_vidrio_sin_tapa"], crudo("alto_total_con_tapa") - crudo("tapa_alto")
AX, AY = D["ancho_maximo"]/2 + .3, crudo("fondo_maximo")/2 + .4
# vista -> derecha, arriba, media caja (u, v), centro en v, sitio en la textura (origen abajo a la izquierda)
an, al, fo = (int(np.ceil(2*x*ESC)) for x in (AX, (ZC + .6)/2, AY))
VIS = {"frente": ((1, 0, 0), (0, 0, 1), AX, (ZC + .6)/2, ZC/2, (MARGEN, fo + 3*MARGEN)),
       "lado": ((0, 1, 0), (0, 0, 1), AY, (ZC + .6)/2, ZC/2, (an + 3*MARGEN, fo + 3*MARGEN)),
       "arriba": ((1, 0, 0), (0, 1, 0), AX, AY, 0, (MARGEN, MARGEN))}
ESC_BASE = (LADO - an - 4*MARGEN)/(2*AX)                     # la base cabe algo mas pequena
VIS["base"] = ((1, 0, 0), (0, -1, 0), AX, AY, 0, (an + 3*MARGEN, MARGEN))
esc = lambda n: ESC_BASE if n == "base" else ESC


def hornear(o, mt=None):
    """mt: material del vidrio; sin el, vidrio claro."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try: p.compute_device_type = t; p.get_devices()
        except TypeError: continue
        if any(x.type == t for x in p.devices):
            for x in p.devices: x.use = x.type == t
            sc.cycles.device = "GPU"; break
    c = sc.cycles; c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces, c.glossy_bounces = 128, True, 24, 24, 8
    sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "RGB"; sc.render.resolution_percentage = 100
    propio = mt; mt = mt or bpy.data.materials.new("vidrio_real"); mt.use_nodes = True; nt = mt.node_tree
    if not propio: nt.nodes.clear()
    if not propio: g, s = nt.nodes.new("ShaderNodeBsdfGlass"), nt.nodes.new("ShaderNodeOutputMaterial"); g.inputs["Roughness"].default_value = 0; g.inputs["IOR"].default_value = 1.5
    if not propio: g.inputs["Color"].default_value = (.988, .993, .992, 1); nt.links.new(g.outputs[0], s.inputs["Surface"])
    o.data.materials.clear(); o.data.materials.append(mt)
    # claro a la altura de los ojos y hacia abajo, cuarto oscuro hacia arriba: de ahi salen los filos oscuros del vidrio grueso
    w = bpy.data.worlds.new("horno"); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes.new, nt.links.new
    tc, sep, mr, ra = (N("ShaderNode" + x) for x in ("TexCoord", "SeparateXYZ", "MapRange", "ValToRGB")); mr.inputs[1].default_value = -1
    L(tc.outputs["Generated"], sep.inputs[0]); L(sep.outputs["Z"], mr.inputs[0]); L(mr.outputs[0], ra.inputs[0]); L(ra.outputs[0], nt.nodes["Background"].inputs[0])
    e = ra.color_ramp.elements; e[0].position, e[0].color = .52, (BLANCO,)*3 + (1,); e[1].position, e[1].color = .78, (.16, .17, .19, 1)
    for a in np.pi/4 + np.arange(4)*np.pi/2:
        l = bpy.data.lights.new("foco", "AREA"); l.size, l.energy = .06, 1.4; q = bpy.data.objects.new("foco", l); sc.collection.objects.link(q)
        q.location = (.35*np.cos(a), .35*np.sin(a), .40); q.rotation_euler = (Vector((0, 0, .05)) - q.location).to_track_quat("-Z", "Y").to_euler(); q.visible_camera = False
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.type, cd.clip_start, cd.sensor_fit = "ORTHO", .001, "VERTICAL"
    out = {}
    for n, (r, u, a, b, cv, _) in VIS.items():
        if n in ("arriba", "base"):                          # arriba y abajo se miran contra fondo claro parejo
            w2 = bpy.data.worlds.new("claro"); w2.use_nodes = True; w2.node_tree.nodes["Background"].inputs[0].default_value = (BLANCO,)*3 + (1,); sc.world = w2
        r, u = Vector(r), Vector(u); at = r.cross(u); cd.ortho_scale = 2*b*MM
        cam.matrix_world = Matrix.Translation(u*cv*MM + at*.3 + (Vector((0, 0, H/2*MM)) if n in ("arriba", "base") else Vector())) @ Matrix((r, u, at)).transposed().to_4x4()
        W_, H_ = int(np.ceil(2*a*esc(n))), int(np.ceil(2*b*esc(n))); sc.render.resolution_x, sc.render.resolution_y = W_, H_
        sc.render.filepath = str(TX / f"tmp_{os.getpid()}.exr"); bpy.ops.render.render(write_still=True)
        i = bpy.data.images.load(sc.render.filepath, check_existing=False); px = np.empty(W_*H_*4, np.float32); i.pixels.foreach_get(px); bpy.data.images.remove(i); out[n] = px.reshape(H_, W_, 4)[..., :3]
    (TX / f"tmp_{os.getpid()}.exr").unlink(); return out


def srgb(c): return np.where(c <= .0031308, c*12.92, 1.055*np.clip(c, 1e-9, None)**(1/2.4) - .055)


def lineal(c): return np.where(c <= .04045, c/12.92, ((np.clip(c, 0, None) + .055)/1.055)**2.4)


def pintar(nombre, fotos, mezcla, fuerza, tinte=(.84, .89, .90)):
    """mezcla: 0 = el visor mezcla en sRGB (navegador), 1 = en luz lineal (iPhone)."""
    T = np.zeros((LADO, LADO, 4), np.float32); T[..., :3] = .8; tinte = np.array(tinte)
    for n, c in fotos.items():
        t = np.clip(srgb(np.clip(c, 0, None))/srgb(np.array(BLANCO)), 0, 1)**fuerza
        if mezcla: t = lineal(t)
        a = np.clip(1 - t.min(-1), 0, .92)[..., None]; col = np.clip((t - (1 - a))/np.maximum(a, 1e-3), 0, 1); col = srgb(col) if mezcla else col
        piso = .07; A = piso + a*(1 - piso); C = (tinte*piso + col*a*(1 - piso))/A        # velo minimo: sin el, el vidrio limpio no refleja nada
        br = np.clip((srgb(np.clip(c, 0, 1.3)).max(-1) - srgb(np.array(BLANCO)) - .02)/.08, 0, 1)[..., None]*.85
        A2 = br + A*(1 - br); C = (br + C*A*(1 - br))/A2; q = np.concatenate([C, A2], -1)
        h, w = q.shape[:2]; x, y = VIS[n][5]; T[y - MARGEN:y + h + MARGEN, x - MARGEN:x + w + MARGEN] = np.pad(q, ((MARGEN,)*2, (MARGEN,)*2, (0, 0)), "edge")[:LADO - y + MARGEN, :LADO - x + MARGEN]
    i = bpy.data.images.new(nombre, LADO, LADO, alpha=True); i.alpha_mode = "CHANNEL_PACKED"; i.pixels.foreach_set(np.round(np.clip(T, 0, 1)*63).astype(np.float32).ravel()/63)
    i.filepath_raw = str(TX / f"{nombre}.png"); i.file_format = "PNG"; i.save(); r = bpy.data.images.load(i.filepath_raw); r.alpha_mode = "CHANNEL_PACKED"; return r


def piel():
    """Exterior con la textura proyectada: cada cara usa la vista hacia la que mira."""
    o = F.vidrio(); o.name = "piel"; me = o.data; uv = me.uv_layers.new(name="UVMap").data
    for f in me.polygons:
        n = np.abs(f.normal); k = "lado" if n[0] > n[1] and n[0] > n[2] else "frente" if n[1] > n[2] else "arriba" if f.normal.z > 0 else "base"
        r, u, a, b, cv, (x, y) = VIS[k]; e = esc(k)
        for l in f.loop_indices:
            p = np.array(me.vertices[me.loops[l].vertex_index].co)/MM; uv[l].uv = ((x + (p @ r + a)*e)/LADO, (y + (p @ u - cv + b)*e)/LADO)
    return o


def material(n, img=None, **k):
    mt = bpy.data.materials.new(n); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes["Principled BSDF"]; mt.use_backface_culling = True
    for x, v in k.items(): b.inputs[x.replace("_", " ")].default_value = v
    if img:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"]); mt.surface_render_method = "BLENDED"
    return mt


def exportar(objs, f):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    if f.suffix == ".glb": bpy.ops.export_scene.gltf(filepath=str(f), use_selection=True, export_yup=True)
    else: bpy.ops.wm.usd_export(filepath=str(f), selected_objects_only=True, export_materials=True, generate_preview_surface=True, convert_orientation=True, convert_world_material=False, export_lights=False, export_cameras=False, export_global_forward_selection="NEGATIVE_Z", export_global_up_selection="Y")
    print("OK", f.name, round(f.stat().st_size/1e6, 2), "MB")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
    real = F.vidrio(); hueco = cavidad(); print("CAPACIDAD ml", round(volumen(hueco)[0], 1), "objetivo", crudo("capacidad_ml"))
    boca = F.objeto("boca", *F.anillos([F.circulo(crudo("boca_radio"), H - crudo("pared_alta") - 3), F.circulo(crudo("boca_radio"), ZC + 1)]), .5)
    boole(hueco, boca, "UNION"); boole(real, hueco, "DIFFERENCE"); print("VIDRIO ml y aristas abiertas", *np.round(volumen(real), 1))
    fotos = hornear(real); real.name = "vidrio_real"
    tapa = F.tapa(); tapa.data.materials[0] = material("tapa_negra", Base_Color=(.035, .033, .036, 1), Metallic=1., Roughness=.16)
    p = piel()
    for var, mez, fz in (("android", 0, 1.), ("ios", 1, 1.15)):
        p.data.materials.clear(); p.data.materials.append(material(f"vidrio_{var}", pintar(f"vidrio_{var}", fotos, mez, fz), Roughness=.04, IOR=1.5)); p.name = "vidrio"
        exportar([p, tapa], SAL / f"muestra_{var}{'.glb' if var == 'android' else '.usdz'}")
    for o in (p, real, tapa): print("TRIS", o.name, sum(len(f.vertices) - 2 for f in o.data.polygons))
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "muestra_vidrio.blend"))


if __name__ == "__main__": main()
