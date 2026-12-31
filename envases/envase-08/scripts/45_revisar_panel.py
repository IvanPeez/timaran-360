"""Fase 6 del Ibiza: revisa el AR de iPhone con panel. Simula los toques (tapa, medidas, colores), comprueba que se ve en cada estado y saca una imagen.
Uso: blender -b --factory-startup --python envases/envase-08/scripts/45_revisar_panel.py -- --envase envase-08"""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from pxr import Sdf, Usd, UsdGeom, UsdShade
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV

PAN = Path(ENV).parents[1] / "web" / "public" / "modelos" / Path(ENV).name / "panel"; SAL = ENV / "renders" / "fase6"; SAL.mkdir(parents=True, exist_ok=True); S0 = "/Root/Scenes/Scene"; LAM = S0 + "/Botones/Lamina"; mal = 0


def abrir(f):
    e = Usd.Stage.Open(str(PAN / f)); global mal
    for b in e.GetPrimAtPath(S0 + "/Behaviors").GetChildren():
        for p in Usd.PrimRange(b):
            for r in p.GetRelationships():
                for t in r.GetTargets():
                    if not e.GetPrimAtPath(t): mal += 1; print("FALTA", p.GetPath(), t)
    return e, set()
def tocar(e, ocultos, que):
    for b in e.GetPrimAtPath(S0 + "/Behaviors").GetChildren():
        d = b.GetChild("Disparo"); obj = d.GetRelationship("affectedObjects").GetTargets() if d.GetRelationship("affectedObjects") else []
        if (que == "inicio" and b.GetName() == "Inicio") or (que != "inicio" and Sdf.Path(que) in obj):
            for c in b.GetChild("Acciones").GetChildren():
                for t in c.GetRelationship("affectedObjects").GetTargets(): (ocultos.discard if c.GetAttribute("type").Get() == "show" else ocultos.add)(str(t))
def ver(e, ocultos): return [p for p in e.Traverse() if p.IsA(UsdGeom.Mesh) and not any(str(p.GetPath()).startswith(o + "/") for o in ocultos)]
def estado(e, ocultos):
    v = [str(p.GetPath()).replace(S0 + "/", "") for p in ver(e, ocultos)]; col = sorted({x.split("/")[0] for x in v if x.startswith("color_")}); caja = UsdGeom.BBoxCache(0, ["default"]); alto = max(caja.ComputeWorldBound(p).ComputeAlignedRange().GetMax()[1] for p in ver(e, ocultos) if "/Envase/" in str(p.GetPath()) or "/Tapa/" in str(p.GetPath()))
    return {"color": col, "tapa": any(x.startswith("Tapa/") for x in v), "interruptor": sorted(x.split("/")[2] for x in v if "/tapa_" in x or "/medidas_" in x), "medidas": sorted({x.split("/")[1] for x in v if x.startswith("medidas/")}), "alto": round(alto*1000, 1)}
def espera(n, s, **q):
    global mal; ok = all(s[k] == v for k, v in q.items()); mal += not ok; print("OK" if ok else "FALLO", n, s)


FOTOS = []
for c in ("rosa", "rojo", "lila", "amarillo"):
    for s in ("", "_sin-tapa"): e, o = abrir(f"{c}{s}.usdz"); tocar(e, o, "inicio"); espera(f"abre {c}{s}", estado(e, o), color=["color_" + c], tapa=not s, alto=165. if s else 178.)
e, o = abrir("lila.usdz"); tocar(e, o, "inicio"); FOTOS.append(set(o))
tocar(e, o, LAM + "/tapa_si"); espera("quitar tapa", estado(e, o), tapa=False, alto=165., medidas=["sin_tapa"], interruptor=["medidas_si", "tapa_no"]); FOTOS.append(set(o))
tocar(e, o, LAM + "/boton_color_rojo"); espera("cambiar a rojo sin tapa", estado(e, o), color=["color_rojo"], tapa=False); FOTOS.append(set(o))
tocar(e, o, LAM + "/medidas_si"); espera("ocultar medidas", estado(e, o), medidas=[], tapa=False); tocar(e, o, LAM + "/tapa_no"); espera("poner tapa", estado(e, o), tapa=True, medidas=[], alto=178.)
tocar(e, o, LAM + "/medidas_no"); espera("mostrar medidas", estado(e, o), medidas=["con_tapa"], color=["color_rojo"])
for p in e.Traverse():
    if p.IsA(UsdGeom.Mesh) and not UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]: mal += 1; print("SIN MATERIAL", p.GetPath())
for k, oc in enumerate(FOTOS):                                         # un archivo por estado: lo oculto se desactiva
    q = Usd.Stage.Open(str(PAN / "lila.usdz"))
    q.SetEditTarget(q.GetSessionLayer())
    for x in oc: q.GetPrimAtPath(x).SetActive(False)
    f = SAL / f"tmp{k}.usdc"; q.Flatten().Export(str(f)); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.usd_import(filepath=str(f)); sc = bpy.context.scene
    for m in bpy.data.materials: m.use_backface_culling = any(m.name.startswith(n) for n in ("cuerpo", "tapa", "tubo", "valvula"))
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, -.001)); m = bpy.data.materials.new("mesa"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.42, .38, .32, 1); bpy.context.object.data.materials.append(m)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.7, .7, .7, 1); l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = .3, 3; a = bpy.data.objects.new("l", l); sc.collection.objects.link(a); a.location = (-.4, -.5, .6); a.rotation_euler = (Vector((0, 0, .05)) - a.location).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = .01; cam.location = (.03, -.42, .30); cam.rotation_euler = (Vector((0, -.02, .068)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cd.lens = 62; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36
    r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = 700, 1000; sc.view_settings.view_transform = "Standard"; r.filepath = str(SAL / f"tmp{k}.png"); bpy.ops.render.render(write_still=True)
A = []
for k in range(3): i = bpy.data.images.load(str(SAL / f"tmp{k}.png")); i.colorspace_settings.name = "Non-Color"; A.append(np.array(i.pixels[:], np.float32).reshape(1000, 700, 4))
o = np.concatenate(A, 1); i = bpy.data.images.new("o", 2100, 1000); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(o.ravel()); i.filepath_raw = str(SAL / "iphone_panel.png"); i.file_format = "PNG"; i.save()
for f in SAL.glob("tmp*"):
    if f.is_file(): f.unlink()
print("REVISION", "FALLO" if mal else "OK")
