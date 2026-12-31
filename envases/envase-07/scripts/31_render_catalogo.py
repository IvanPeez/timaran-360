"""Fase 4: renders con materiales. Modos: comparar | catalogo | calibrar <carpeta temporal>
Uso: blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/31_render_catalogo.py -- --envase envase-07 comparar [vista ...]"""
import sys
from pathlib import Path
AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
import vale
vale.cargar("31_render_catalogo.py", {
    'ARG = sys.argv[sys.argv.index("--") + 1:]': 'ARG = sys.argv[sys.argv.index("--envase") + 2:]',
    '(AQUI / "camaras.json")': '(RAIZ / "camaras.json")',
    'AQUI / "30_materiales.py"': f'Path({str(AQUI)!r}) / "30_materiales.py"',
    # la foto de la base se tomo con el envase boca abajo: mesa detras de la tapa y luces del lado de la base
    "Matrix.Translation((0, 0, -APOYO))": "Matrix.Translation((0, 0, .0972 if n == 'base' else -APOYO))".replace(".0972", repr(vale.comun.m("alto_total_con_tapa") + .0002)),
    "luz(h*d + lado*l + Vector((0, 0, z)), t, w)": "luz(h*d + lado*l + Vector((0, 0, -z if n == 'base' else z)), t, w)",
    "np.clip(T[:, 0], 5, 77)": "np.clip(T[:, 0], 5, 61)",               # alturas donde se lee el color
    "px((-20, y, z)), px((20, y, z))": "px((-15, y, z)), px((15, y, z))"})
