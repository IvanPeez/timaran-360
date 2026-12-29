"""Fase 4 de Rassas: materiales de los cuatro colores. Datos en materiales.json.
Uso: blender -b envases/envase-02/blender/envase_trabajo.blend --python envases/envase-02/scripts/30_materiales.py -- --envase envase-02   (despues de 20_detalle.py)
Deja puesto el transparente y guarda los demas en el archivo. Para ver otro: aplicar("dorado")."""
import json, sys
from pathlib import Path
import bpy
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "comun")]
from comun import ENV, MM
FICHA = json.loads((ENV / "materiales.json").read_text(encoding="utf-8")); COLORES = list(FICHA["variantes"])


def nuevo(nombre, **kw):
    v = bpy.data.materials.get(nombre)
    if v: bpy.data.materials.remove(v)
    mt = bpy.data.materials.new(nombre); mt.use_nodes = True; mt.use_fake_user = True
    for k, x in kw.items(): mt.node_tree.nodes["Principled BSDF"].inputs[k.replace("_", " ")].default_value = x
    return mt


def solido(n, c, metal, rug): return nuevo(n, Base_Color=(*c, 1), Metallic=float(metal), Roughness=rug, IOR=1.5)


def vidrio(n, tinte=None):
    """Vidrio con refraccion. El tono propio va en el volumen; la pintura (tinte) solo en la cara exterior."""
    v = nuevo(n); nt = v.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    g, a, s = N("ShaderNodeBsdfGlass"), N("ShaderNodeVolumeAbsorption"), N("ShaderNodeOutputMaterial")
    g.inputs["Color"].default_value = (1, 1, 1, 1); g.inputs["Roughness"].default_value = 0; g.inputs["IOR"].default_value = FICHA["vidrio_ior"]
    k = -np.log(FICHA["vidrio_paso"])/.075; dens = float(k.max())/.9                  # absorcion = densidad * (1 - color)
    a.inputs["Density"].default_value = dens; a.inputs["Color"].default_value = (*(1 - k/dens), 1); L(g.outputs[0], s.inputs["Surface"]); L(a.outputs[0], s.inputs["Volume"])
    if tinte:
        tc, sep, div, ra, at, mx = (N("ShaderNode" + x) for x in ("TexCoord", "SeparateXYZ", "Math", "ValToRGB", "Attribute", "Mix")); top = tinte[-1][0]*MM
        div.operation = "DIVIDE"; div.inputs[1].default_value = top; L(tc.outputs["Object"], sep.inputs[0]); L(sep.outputs["Z"], div.inputs[0]); L(div.outputs[0], ra.inputs[0])
        e = ra.color_ramp.elements; ra.color_ramp.interpolation = "EASE"
        while len(e) < len(tinte): e.new(1)
        for x, (z, *c) in zip(e, tinte): x.position = z*MM/top; x.color = (*c, 1)
        at.attribute_name = "exterior"; mx.data_type = "RGBA"; mx.inputs[6].default_value = (1, 1, 1, 1); L(at.outputs["Fac"], mx.inputs[0]); L(ra.outputs[0], mx.inputs[7]); L(mx.outputs[2], g.inputs["Color"])
    return v


def crear():
    for c, d in FICHA["variantes"].items():
        solido(f"vidrio_{c}", *d["opaco"]) if "opaco" in d else vidrio(f"vidrio_{c}", d.get("tinte"))
        solido(f"tapa_{c}", *d["tapa"]); solido(f"cordon_{c}", *d["cordon"])
    nuevo("valvula_plastico", Base_Color=(*FICHA["valvula_color"], 1), Roughness=FICHA["valvula_rugosidad"], Transmission_Weight=.75, IOR=1.45)
    nuevo("tubo_plastico", Base_Color=(*FICHA["tubo_color"], 1), Roughness=FICHA["tubo_rugosidad"], Transmission_Weight=.9, IOR=1.45)


def marcar():
    """Marca la cara exterior del vidrio (la pintada) y el cordon dentro de la malla de la tapa."""
    from interior import F
    from mathutils.bvhtree import BVHTree
    ref = F.vidrio(); T = BVHTree.FromPolygons([v.co[:] for v in ref.data.vertices], [p.vertices[:] for p in ref.data.polygons]); bpy.data.objects.remove(ref)
    me = bpy.data.objects["vidrio"].data; q = me.attributes.get("exterior")
    if q: me.attributes.remove(q)
    ext = np.array([T.find_nearest(p.center)[3] < .5*MM for p in me.polygons], np.float32); me.attributes.new("exterior", "FLOAT", "FACE").data.foreach_set("value", ext)
    me = bpy.data.objects["tapa"].data; E = np.array([e.vertices[:] for e in me.edges]); r = np.arange(len(me.vertices))
    while True:                                                                        # piezas sueltas: el cordon es la mas grande
        m = np.minimum(r[E[:, 0]], r[E[:, 1]]); q = r.copy(); np.minimum.at(q, E[:, 0], m); np.minimum.at(q, E[:, 1], m); q = q[q]
        if (q == r).all(): break
        r = q
    ids, n = np.unique(r, return_counts=True); gr = ids[n.argmax()]; i = np.array([int(r[p.vertices[0]] == gr) for p in me.polygons], np.int32)
    q = me.attributes.get("cordon"); q = q or me.attributes.new("cordon", "INT", "FACE"); q.data.foreach_set("value", i)
    print("EXTERIOR caras", int(ext.sum()), "de", len(ext), "| PIEZAS DE LA TAPA", len(ids), "caras del cordon", int(i.sum()), "de", len(i))


def aplicar(c):
    M = bpy.data.materials
    for n, ms in (("vidrio", (f"vidrio_{c}",)), ("tapa", (f"tapa_{c}", f"cordon_{c}")), ("valvula", ("valvula_plastico",)), ("tubo", ("tubo_plastico",))):
        me = bpy.data.objects[n].data; me.materials.clear()
        for x in ms: me.materials.append(M[x])
    me = bpy.data.objects["tapa"].data; i = np.zeros(len(me.polygons), np.int32); me.attributes["cordon"].data.foreach_get("value", i); me.polygons.foreach_set("material_index", i); me.update()


if __name__ == "__main__":
    for x in list(bpy.data.materials): bpy.data.materials.remove(x)
    crear(); marcar(); aplicar("transparente"); print("MATERIALES", [x.name for x in bpy.data.materials])
    bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend"))
