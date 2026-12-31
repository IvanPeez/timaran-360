"""Fase 2: muestra de vidrio con la planta, las filas y las columnas de este envase, sin hombro, ventana ni tapa.
Usa la muestra de Vale de 100 ml, aprobada en iPhone y Android, y cambia el numero de filas y columnas y el degradado.
Uso: blender -b --factory-startup --python envases/envase-07/scripts/10_muestra_vidrio.py -- --envase envase-07"""
import sys
from pathlib import Path
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "comun"))
import comun
comun.RAIZ = comun.ENV                        # lee y guarda en la carpeta de este envase
VALE = AQUI.parents[2] / "scripts" / "10_muestra_vidrio.py"
CAMBIOS = {                                   # texto de la muestra de Vale -> texto para este envase
    "FILAS, COLUMNAS, TEX = 4, 24, 1024": f"FILAS, COLUMNAS, TEX = {comun.crudo('puntas_filas')}, {comun.crudo('puntas_columnas')}, 1024",
    # colores ajustados con el promedio de la foto de atras: mas oscuro y con el azul mas abajo que el bloque de Vale
    "np.array([62, 56, 226])/255, np.array([146, 146, 238])/255, np.array([246, 247, 253])/255": "np.array([46, 42, 196])/255, np.array([112, 114, 212])/255, np.array([212, 215, 230])/255",
    "(v - .22)/.78": "(v - .06)/.76",
}
codigo = VALE.read_text(encoding="utf-8")
for a, b in CAMBIOS.items():
    assert codigo.count(a) == 1, f"cambio la muestra de Vale: no esta {a}"
    codigo = codigo.replace(a, b)
exec(compile(codigo, str(VALE), "exec"), {"__name__": "__main__", "__file__": str(VALE)})
for v, ext in (("android", "glb"), ("ios", "usdz")):                       # un mismo nombre para las dos variantes
    (comun.ENV / "export/muestra" / f"muestra_{v}.{ext}").replace(comun.ENV / "export/muestra" / f"vale50_muestra.{ext}")
