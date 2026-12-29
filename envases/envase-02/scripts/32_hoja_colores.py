"""Junta las fotos de color con los renders: comparacion_colores.png (foto | render) y colores.png (los cuatro).
Uso: blender -b --factory-startup --python envases/envase-02/scripts/32_hoja_colores.py -- --envase envase-02"""
import sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "comun"))
from comun import ENV
R, F = ENV / "referencias", ENV / "renders" / "fase4"; ALTO, ANCHO = 1000, 800


def leer(p, caja=None):
    """caja: x0, x1, y0, y1 en fracciones, desde arriba a la izquierda. Sale recortada a 800 x 1000."""
    i = bpy.data.images.load(str(p)); i.colorspace_settings.name = "Non-Color"; w, h = i.size; x0, x1, y0, y1 = caja or (0, 1, 0, 1)
    f = ALTO/((y1 - y0)*h); i.scale(round(w*f), round(h*f)); w, h = i.size; a = np.array(i.pixels[:], np.float32).reshape(h, w, 4); bpy.data.images.remove(i)
    cx = round((x0 + x1)/2*w); b = round((1 - y1)*h); x = min(max(cx - ANCHO//2, 0), max(w - ANCHO, 0)); a = a[b:b + ALTO, x:x + ANCHO]
    return np.pad(a, ((0, ALTO - a.shape[0]), (0, ANCHO - a.shape[1]), (0, 0)), "edge")


def guardar(a, p): i = bpy.data.images.new("x", a.shape[1], a.shape[0]); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(a.ravel()); i.filepath_raw = str(p); i.file_format = "PNG"; i.save()


r = {c: leer(F / f"{c}_catalogo_frente.png") for c in ("dorado", "rojo", "negro")}
fo = [leer(R / "07-dorado.jpg", (.02, .98, .03, .84)), leer(R / "08-rojo-negro.jpg", (.05, .58, .14, .87)), leer(R / "08-rojo-negro.jpg", (.45, .93, .14, .87))]
guardar(np.concatenate([np.concatenate([r["dorado"], r["rojo"], r["negro"]], 1), np.concatenate(fo, 1)], 0), F / "comparacion_colores.png")
g = [leer(F / f"{p}catalogo_tres_cuartos.png") for p in ("", "dorado_", "rojo_", "negro_")]; guardar(np.concatenate(g, 1), F / "colores.png"); print("OK")
