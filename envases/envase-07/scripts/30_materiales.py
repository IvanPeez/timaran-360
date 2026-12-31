"""Fase 4: vidrio azul degradado, tapa negra brillante, valvula y tubo. Colores en materiales.json de este envase.
Uso: blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/30_materiales.py -- --envase envase-07   (despues de 20_detalle.py)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import vale
V = vale.cargar("30_materiales.py", {'FICHA = RAIZ / "scripts" / "materiales.json"': 'FICHA = RAIZ / "materiales.json"'}, "__main__" if __name__ == "__main__" else "materiales_vale")
FICHA, aplicar = V.FICHA, V.aplicar


def variante(nombre):
    """Pone en el modelo el color indicado de materiales.json: tinte, tapa metalica o vidrio opaco."""
    import json, bpy
    d = json.loads(FICHA.read_text(encoding="utf-8")); v = d["variantes"][nombre]
    if v.get("tinte"): d["vidrio_tinte"] = v["tinte"]
    if "tapa" in v: d["tapa_color"], d["tapa_rugosidad"] = v["tapa"][0], v["tapa"][2]
    aplicar(d)
    if "tapa" in v: bpy.data.materials["tapa_negra"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = v["tapa"][1]
    if "opaco" in v:
        mt, _ = V.nuevo("vidrio_opaco", Base_Color=(*v["opaco"], 1), Roughness=.08, IOR=1.5); me = bpy.data.objects["vidrio"].data
        for i in range(len(me.materials)): me.materials[i] = mt
    return v
