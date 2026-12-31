"""Vistas extra de la fase 3, con el script de Vale: tres cuartos, tapa, ventana, interior y base.
Uso: blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/21_render_detalle.py -- --envase envase-07"""
import runpy, sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "envases" / "comun"))
import comun
comun.RAIZ = comun.ENV                        # guarda en la carpeta de este envase
runpy.run_path(str(RAIZ / "scripts" / "21_render_detalle.py"))
