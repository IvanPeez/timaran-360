"""Fase 4 del corrugado: cristal transparente. Datos en materiales.json.
Uso: blender -b envases/envase-03/blender/envase_trabajo.blend --python envases/envase-03/scripts/30_materiales.py -- --envase envase-03   (despues de 20_detalle.py)"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV
FICHA = json.loads((ENV / "materiales.json").read_text(encoding="utf-8"))


def vidrio(n="vidrio_transparente"):
    """Vidrio con refraccion. El tono va en el volumen: solo se nota donde el vidrio es grueso."""
    v = bpy.data.materials.get(n)
    if v: bpy.data.materials.remove(v)
    v = bpy.data.materials.new(n); v.use_nodes = True; nt = v.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    g, a, s = N("ShaderNodeBsdfGlass"), N("ShaderNodeVolumeAbsorption"), N("ShaderNodeOutputMaterial")
    g.inputs["Color"].default_value = (1, 1, 1, 1); g.inputs["Roughness"].default_value = 0; g.inputs["IOR"].default_value = FICHA["vidrio_ior"]
    k = -np.log(FICHA["vidrio_paso"])/.075; dens = float(k.max())/.9                  # absorcion = densidad * (1 - color)
    a.inputs["Density"].default_value = dens; a.inputs["Color"].default_value = (*(1 - k/dens), 1); L(g.outputs[0], s.inputs["Surface"]); L(a.outputs[0], s.inputs["Volume"]); return v


def aplicar(): me = bpy.data.objects["vidrio"].data; me.materials.clear(); me.materials.append(bpy.data.materials.get("vidrio_transparente") or vidrio())


if __name__ == "__main__":
    for x in list(bpy.data.materials): bpy.data.materials.remove(x)
    vidrio(); aplicar(); print("MATERIALES", [x.name for x in bpy.data.materials]); bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend"))
