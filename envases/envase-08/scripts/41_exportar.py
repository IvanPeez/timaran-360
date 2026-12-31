"""Fase 5 del Ibiza: version ligera. Por cada color de materiales.json, un GLB y un USDZ con tapa y otro par sin tapa, en export/final.
Uso: blender -b --factory-startup --python envases/envase-08/scripts/41_exportar.py -- --envase envase-08
Despues: node envases/comun/optimizar.mjs envase-08 ibiza"""
import sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
import piezas as P, detalle as T
from piezas import MAT

P.SAL = P.ENV / "export" / "final"; P.TX = P.SAL / "texturas"
bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
c = P.cuerpo(); v = T.unir([T.rosca(4), T.banda(), *T.boton(64)], "valvula"); t = T.unir(P.tubo(), "tubo"); k = T.tapa()
for o in (v, t, k): P.vestir(o, P.material(o.name, *MAT[o.name]))
for o in (c, v, t, k): o.data.name = o.name
n = {o.name: sum(len(f.vertices) - 2 for f in o.data.polygons) for o in (c, v, t, k)}; print("TRIS", sum(n.values()), n)
for color, x in MAT["variantes"].items():
    for s, ext in (("android", "glb"), ("ios", "usdz")):
        capas = P.color_capas(x, ext == "usdz"); P.vestir(t, P.material("tubo", capas["tubo"], MAT["tubo"][1])); P.vestir(c, P.material("cuerpo", None, MAT["cuerpo_rugosidad"], P.textura(ext == "usdz", capas, "cuerpo_" + color), MAT["cuerpo_ior"]))
        P.exportar([c, v, t, k], P.SAL / f"envase_{color}_{s}.{ext}"); P.exportar([c, v, t], P.SAL / f"envase_{color}_sin-tapa_{s}.{ext}"); [bpy.data.materials.remove(o.data.materials[0]) for o in (c, t)]
