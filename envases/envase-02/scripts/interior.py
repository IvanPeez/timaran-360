"""Hueco interior del vidrio y operaciones entre solidos. Lo usan 10_muestra_vidrio.py y 20_detalle.py."""
import importlib.util
from pathlib import Path
import bpy, bmesh
import numpy as np
from comun import crudo
_e = importlib.util.spec_from_file_location("forma", Path(__file__).resolve().parent / "01_forma_base.py"); F = importlib.util.module_from_spec(_e); _e.loader.exec_module(F)
D = F.D; H, ZC = D["alto_vidrio_sin_tapa"], crudo("alto_total_con_tapa") - crudo("tapa_alto")


def cavidad():
    """Hueco interior: misma silueta, con el grosor de pared descontado, mas el paso del cuello."""
    b, l, a, f = (crudo("pared_" + k) for k in ("base", "lateral", "alta", "frente")); h = H - b - a
    d = {**D, "ancho_maximo": D["ancho_maximo"] - 2*l, "alto_vidrio_sin_tapa": h, "lado_z_maximo": D["lado_z_maximo"] - b,
         "esquina_baja_x": D["esquina_baja_x"] - l*.6, "esquina_baja_z": D["esquina_baja_z"] - l*.6, "esquina_alta_x": D["esquina_alta_x"] - l*.6, "esquina_alta_z": D["esquina_alta_z"] - l*.4,
         **{k: D[k] - 2*f for k in ("fondo_centro_abajo", "fondo_centro_medio", "fondo_centro_arriba")}}
    v, c = F.cuerpo(d, crudo("cavidad_canto_radio")); return F.objeto("cavidad", [p + np.array([0, 0, b]) for p in v], c, .5)


def boole(o, k, tipo):
    m = o.modifiers.new("b", "BOOLEAN"); m.operation, m.solver, m.object = tipo, "EXACT", k
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me
    bpy.data.objects.remove(k); F.suave(me)


def volumen(o): b = bmesh.new(); b.from_mesh(o.data); r = b.calc_volume(signed=True)*1e6, sum(not e.is_manifold for e in b.edges); b.free(); return r


