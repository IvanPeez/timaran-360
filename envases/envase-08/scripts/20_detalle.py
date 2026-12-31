"""Fase 3 del Ibiza: todas las piezas con su detalle. Revisa que cada malla quede cerrada y que nada se atraviese.
Uso: blender -b --factory-startup --python envases/envase-08/scripts/20_detalle.py -- --envase envase-08"""
import sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import piezas as P, detalle as T
from piezas import R, D, MM

bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
o = {x.name: x for x in T.todo()}
for x in o.values(): R.informe(x)
from mathutils.bvhtree import BVHTree
g = bpy.context.evaluated_depsgraph_get(); arbol = {n: BVHTree.FromObject(x, g) for n, x in o.items()}
print("CHOQUES", [(a, b, len(arbol[a].overlap(arbol[b]))) for a, b in (("tapa", "cuerpo"), ("tapa", "rosca"), ("tapa", "boton"), ("tubo", "cuerpo")) if arbol[a].overlap(arbol[b])])
v = T.unir([o[n] for n in ("rosca", "banda", "boton", "boquilla")], "valvula"); t = T.unir([o["tubo"], o["funda"]], "tubo")
for x in (o["cuerpo"], v, t, o["tapa"]): x.data.materials.clear(); m = bpy.data.materials.new("gris_" + x.name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*[R.si.COLOR.get(x.name, .7)]*3, 1); b.inputs["Roughness"].default_value = .45; x.data.materials.append(m)
print("OBJETOS", [x.name for x in bpy.data.objects], "TRIS", sum(len(f.vertices) - 2 for x in bpy.data.objects for f in x.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=str(P.ENV / "blender" / "envase_trabajo.blend"))
