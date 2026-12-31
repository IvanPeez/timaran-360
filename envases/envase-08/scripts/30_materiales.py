"""Fase 4 del Ibiza: PET de cuatro colores, tapa blanca mate, valvula blanca brillante y tubo translucido. Deja envase_trabajo.blend con los cuatro materiales y el lila puesto.
Uso: blender -b envases/envase-08/blender/envase_trabajo.blend --python envases/envase-08/scripts/30_materiales.py -- --envase envase-08"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV, MM, crudo

MAT = json.loads((ENV / "materiales.json").read_text(encoding="utf-8")); lin = lambda c: tuple((x/12.92 if x <= .04045 else ((x + .055)/1.055)**2.4) for x in (v/255 for v in c))


def nuevo(n): m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; m.use_fake_user = True; return m
def liso(n, color, rug, sub=0):
    m = nuevo(n); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rug; b.inputs["Subsurface Weight"].default_value = sub; b.inputs["Subsurface Scale"].default_value = .002; return m
def pet(n, color):
    """Cada cara tine un poco: la luz cruza cuatro al pasar por las dos paredes."""
    m = nuevo(n); nt = m.node_tree; nt.nodes.clear(); g, s = nt.nodes.new("ShaderNodeBsdfGlass"), nt.nodes.new("ShaderNodeOutputMaterial"); g.inputs["Roughness"].default_value = 0; g.inputs["IOR"].default_value = 1.5; g.inputs["Color"].default_value = (*color, 1); 
    t, x, l = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath"); t.inputs[0].default_value = (*color, 1)     # la luz de los focos entra y alumbra el tubo
    nt.links.new(l.outputs["Is Shadow Ray"], x.inputs[0]); nt.links.new(g.outputs[0], x.inputs[1]); nt.links.new(t.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], s.inputs["Surface"]); return m


def todo():
    o = {n: bpy.data.objects[n] for n in ("cuerpo", "valvula", "tubo", "tapa")}
    for n, sub in (("tapa", 0), ("valvula", 0), ("tubo", 0)): c, r = MAT[n]; o[n].data.materials.clear(); o[n].data.materials.append(liso(n, lin(c), r, sub))
    for k, v in MAT["variantes"].items(): pet("pet_" + k, v["pet"]); pet("disco_" + k, v["disco"])
    me = o["cuerpo"].data; me.materials.clear(); me.materials.append(None); me.materials.append(None); r1, z1 = crudo("fondo_perfil")[1][0]*MM, (max(z for _, z in crudo("fondo_perfil")) + .5)*MM
    for f in me.polygons: c = f.center; f.material_index = int(np.hypot(c.x, c.y) < r1 and c.z < z1)
    poner(o["cuerpo"], MAT["inicial"]); return o
def poner(cuerpo, k): cuerpo.data.materials[0], cuerpo.data.materials[1] = bpy.data.materials["pet_" + k], bpy.data.materials["disco_" + k]


if __name__ == "__main__": todo(); bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend")); print("OK materiales", list(MAT["variantes"]))
