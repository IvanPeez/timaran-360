"""Reimporta los USDZ de iPhone de un envase redondo, comprueba piezas, medidas y transparencia, y los fotografia juntos.
Uso: blender -b --factory-startup --python envases/comun/redondo_43_revisar_usdz.py -- --envase envase-05 [--colores celeste,naranja --hoja iphone_pintados.png]"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ENV, crudo
import redondo as R
from pxr import Usd, UsdGeom, UsdShade

PIEZAS = ["estrias", "fondo", "reflejo_0", "reflejo_1", "tapa", "tubo", "valvula", "vidrio"]; CLAROS = 5; VAR = json.loads((ENV / "materiales.json").read_text(encoding="utf-8"))["variantes"]; SAL = ENV / "renders" / "fase5"; SAL.mkdir(parents=True, exist_ok=True)
if "--colores" in sys.argv: VAR = {c: VAR[c] for c in sys.argv[sys.argv.index("--colores") + 1].split(",")}
HOJA = sys.argv[sys.argv.index("--hoja") + 1] if "--hoja" in sys.argv else "iphone_usdz.png"
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; mal = 0; A = max(crudo("vidrio_diametro"), crudo("tapa_diametro"))
for k, c in enumerate(VAR):
    f = str(ENV / "export" / "muestra" / f"{R.si.PREFIJO}_{c}.usdz"); antes = set(bpy.data.objects); bpy.ops.wm.usd_import(filepath=f); nuevos = [o for o in bpy.data.objects if o not in antes]; bpy.context.view_layer.update()
    P = np.array([o.matrix_world @ v.co for o in nuevos if o.type == "MESH" for v in o.data.vertices])*1000; med = P.max(0) - P.min(0); esc = Usd.Stage.Open(f)
    mallas = sorted(p.GetName() for p in esc.Traverse() if p.IsA(UsdGeom.Mesh)); claros = 0
    for p in esc.Traverse():
        if p.IsA(UsdGeom.Mesh): s = UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0].ComputeSurfaceSource("")[0]; claros += s.GetInput("opacity").HasConnectedSource()
    pin = "cuerpo" in VAR[c]; ok = mallas == (["tapa", *(["valvula"] if hasattr(R.si, "valvula") else []), "vidrio"] if pin else PIEZAS) and claros == (0 if pin else CLAROS) and np.allclose(med, (A, A, crudo("alto_total_con_tapa")), atol=.1) and abs(P.min(0)[2]) < .05; mal += not ok
    print("USDZ", "OK" if ok else "FALLO", c, "mm", med.round(1), "transparentes", claros, mallas)
    for o in nuevos:
        if o.parent is None: o.location.x += (k - (len(VAR) - 1)/2)*.05
for m in bpy.data.materials: m.use_backface_culling = True
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .6, .55, 1)
for x, e in ((-.3, 3), (.35, 5)):
    l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = .25, e; q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = (x, -.5, .35); q.rotation_euler = (Vector((0, 0, .06)) - q.location).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens, cd.clip_start = 70, .01; cam.location = (0, -.62*max(1, len(VAR)/6), .27); cam.rotation_euler = (Vector((0, 0, .06)) - cam.location).to_track_quat("-Z", "Y").to_euler()
r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = 1600, 800; sc.view_settings.view_transform = "Standard"; r.filepath = str(SAL / HOJA); bpy.ops.render.render(write_still=True)
print("REVISION", "FALLO" if mal else "OK")
