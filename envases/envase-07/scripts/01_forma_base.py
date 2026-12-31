"""Fase 1: silueta, hombros, ventana y tapa, sin puntas ni hoyuelos. Usa el generador de Vale de 100 ml con las medidas de este envase.
Uso: blender -b --factory-startup --python envases/envase-07/scripts/01_forma_base.py -- --envase envase-07"""
import importlib.util, sys
from pathlib import Path
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "comun"))
import comun                                  # el generador importa este mismo modulo, ya cargado
comun.RAIZ = comun.ENV                        # y guarda en la carpeta de este envase
_e = importlib.util.spec_from_file_location("forma_vale", AQUI.parents[2] / "scripts" / "01_forma_base.py")
forma = importlib.util.module_from_spec(_e); _e.loader.exec_module(forma)
assert forma.RAIZ == comun.ENV, "el generador no apunta a este envase"

if __name__ == "__main__": forma.main()
