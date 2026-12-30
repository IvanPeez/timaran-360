"""Fase 3 de un envase redondo: vidrio con interior y hoyo estriado, tapa, valvula y tubo.
Uso: blender -b --factory-startup --python envases/comun/redondo_20_detalle.py -- --envase envase-05"""
import sys
from pathlib import Path
import bpy, bmesh
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import ENV, crudo
import redondo as R, redondo_vidrio as V

HOLGURA = .05                                                          # separacion entre vidrio y tapa, para que no se solapen caras (mm)
bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system, u.scale_length, u.length_unit = "METRIC", 1, "MILLIMETERS"
D = R.numeros(); v, c = V.real(True); v.name = v.data.name = "vidrio"; print("CAPACIDAD ml", round(c, 1), "dato", crudo("capacidad_ml"))
for p in v.data.vertices:
    if p.co.z > (D["alto_vidrio"] - .01)*.001: p.co.z = (D["alto_vidrio"] - HOLGURA)*.001
ob = [v, R.objeto("tapa", R.si.tapa(D), R.si.COLOR["tapa"]), R.objeto("valvula", crudo("valvula_perfil"), .5, 40), R.barrer("tubo", R.curva(crudo("tubo_recorrido"), 48), D["tubo_diametro"]/2, .7)]; A = {}
for o in ob:
    bm = bmesh.new(); bm.from_mesh(o.data)
    if o is v: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6); bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data); R.suave(o.data); R.informe(o); A[o.name] = BVHTree.FromBMesh(bm); bm.free()
for a, b in (("vidrio", "tapa"), ("vidrio", "valvula"), ("vidrio", "tubo"), ("tapa", "valvula")): print("CRUCE", a, b, len(A[a].overlap(A[b])))
bpy.ops.wm.save_as_mainfile(filepath=str(ENV / "blender" / "envase_trabajo.blend"))
