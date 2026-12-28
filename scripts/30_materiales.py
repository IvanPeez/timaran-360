"""Fase 4: materiales de catalogo (vidrio con degradado, tapa negra brillante, valvula y tubo). Envase vacio, sin logo.
Uso: blender -b blender/envase_trabajo.blend --python scripts/30_materiales.py   (despues de 20_detalle.py)"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import RAIZ, MM

FICHA = RAIZ / "scripts" / "materiales.json"


def nuevo(nombre, **kw):
    v = bpy.data.materials.get(nombre)
    if v: bpy.data.materials.remove(v)
    mt = bpy.data.materials.new(nombre); mt.use_nodes = True
    b = mt.node_tree.nodes["Principled BSDF"]
    for k, x in kw.items(): b.inputs[k.replace("_", " ")].default_value = x
    return mt, b


def aplicar(d=None):
    d = d or json.loads(FICHA.read_text(encoding="utf-8"))
    ior = d["vidrio_ior"]
    # la pintura azul va por fuera: tinte segun la altura, en metros, del propio modelo
    mt, _ = nuevo("vidrio_pintado"); nt = mt.node_tree; nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    geo, sep, mul, ramp, gl, out = (N("ShaderNode" + t) for t in ("TexCoord", "SeparateXYZ", "Math", "ValToRGB", "BsdfGlass", "OutputMaterial"))
    T = d["vidrio_tinte"]; tope = T[-1][0]*MM
    mul.operation = "DIVIDE"; mul.inputs[1].default_value = tope
    L(geo.outputs["Object"], sep.inputs[0]); L(sep.outputs["Z"], mul.inputs[0]); L(mul.outputs[0], ramp.inputs[0])
    e = ramp.color_ramp.elements; ramp.color_ramp.interpolation = "EASE"
    while len(e) < len(T): e.new(1)
    for x, (z, *c) in zip(e, T): x.position = z*MM/tope; x.color = (*c, 1)
    gl.inputs["Roughness"].default_value = 0; gl.inputs["IOR"].default_value = ior
    # cantos suavizados, como el vidrio moldeado: solo afecta al brillo, no a la geometria
    bi = N("ShaderNodeBevel"); bi.samples = 8; bi.inputs["Radius"].default_value = d["vidrio_canto_mm"]*MM
    L(bi.outputs[0], gl.inputs["Normal"])
    L(ramp.outputs[0], gl.inputs["Color"]); L(gl.outputs[0], out.inputs["Surface"])
    claro, _ = nuevo("vidrio_interior"); nt = claro.node_tree; nt.nodes.clear()
    g2, o2 = nt.nodes.new("ShaderNodeBsdfGlass"), nt.nodes.new("ShaderNodeOutputMaterial")
    g2.inputs["Color"].default_value = (1, 1, 1, 1); g2.inputs["Roughness"].default_value = 0; g2.inputs["IOR"].default_value = ior
    nt.links.new(g2.outputs[0], o2.inputs["Surface"])
    tapa, _ = nuevo("tapa_negra", Base_Color=(*d["tapa_color"], 1), Roughness=d["tapa_rugosidad"], IOR=1.5)
    val, _ = nuevo("valvula_plastico", Base_Color=(*d["valvula_color"], 1), Roughness=d["valvula_rugosidad"], Transmission_Weight=.5)
    tub, _ = nuevo("tubo_plastico", Base_Color=(*d["tubo_color"], 1), Roughness=d["tubo_rugosidad"], Transmission_Weight=.8, IOR=1.45)
    for n, ms in (("vidrio", (mt, claro)), ("tapa", (tapa,)), ("valvula", (val,)), ("tubo", (tub,))):
        me = bpy.data.objects[n].data
        me.materials.clear()
        for x in ms: me.materials.append(x)
    me = bpy.data.objects["vidrio"].data
    i = np.zeros(len(me.polygons), np.int32); me.attributes["interior"].data.foreach_get("value", i)
    me.polygons.foreach_set("material_index", i); me.update()
    return int(i.sum())


if __name__ == "__main__":
    print("MATERIALES caras interiores", aplicar())
    for x in list(bpy.data.materials):
        if x.users == 0: bpy.data.materials.remove(x)
    print("MATERIALES", [(o.name, [s.name for s in o.material_slots]) for o in bpy.data.objects])
    bpy.ops.wm.save_as_mainfile(filepath=str(RAIZ / "blender" / "envase_trabajo.blend"))
