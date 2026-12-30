"""Fase 1 de un envase redondo: solidos lisos de su silueta.py, sin interior ni detalle.
Uso: blender -b --factory-startup --python envases/comun/redondo_01_forma.py -- --envase envase-05"""
import sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ENV
import redondo as R

bpy.ops.wm.read_factory_settings(use_empty=True)
u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
for n, p in R.si.partes(R.numeros()).items(): R.informe(R.objeto(n, p, R.si.COLOR[n]))
bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend"))
