"""Fase 5a: fotografia el vidrio con refraccion real, columna a columna, para pintarlo en la textura.
Uso: blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/40_hornear.py -- --envase envase-07 azul   (tambien rosa, humo y cristal; despues de 30_materiales.py)"""
import sys
from pathlib import Path
AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
import vale
vale.atlas()
vale.cargar("40_hornear.py", {
    'NOMBRE = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "azul"': 'NOMBRE = sys.argv[-1]',
    'AQUI / "30_materiales.py"': f'Path({str(AQUI)!r}) / "30_materiales.py"'})
