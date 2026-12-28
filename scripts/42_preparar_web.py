"""Optimiza y valida los GLB con gltf-transform y deja los modelos y las medidas listos en web/.
Uso: python scripts/42_preparar_web.py   (despues de 41_exportar.py)"""
import json, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent
FIN, MOD = R / "export" / "final", R / "web" / "modelos"; MOD.mkdir(parents=True, exist_ok=True)
F = json.loads((R / "scripts" / "materiales.json").read_text(encoding="utf-8"))["variantes"]
M = {k: v["valor"] for k, v in json.loads((R / "medidas.json").read_text(encoding="utf-8")).items() if isinstance(v, dict) and "valor" in v}
NPX = [shutil.which("npx"), "--yes", "@gltf-transform/cli@4"]
NO = [x for k in ("compress", "texture-compress", "simplify", "join", "flatten", "instance", "palette", "weld") for x in (f"--{k}", "false")]


def uno(c):
    o, d = FIN / f"envase_{c}_android.glb", MOD / f"envase_{c}.glb"
    subprocess.run([*NPX, "optimize", str(o), str(d), *NO], check=True, capture_output=True)
    t = subprocess.run([*NPX, "validate", str(d)], capture_output=True, text=True, encoding="utf-8").stdout
    shutil.copyfile(FIN / f"envase_{c}_ios.usdz", MOD / f"envase_{c}.usdz")
    return c, "No errors found" in t and "No warnings found" in t, *(round((MOD / f"envase_{c}.{e}").stat().st_size/1e6, 2) for e in ("glb", "usdz"))


with ThreadPoolExecutor(3) as ex:
    for r in ex.map(uno, F): print("OK" if r[1] else "FALLO", r[0], "GLB MB", r[2], "USDZ MB", r[3])
datos = {"medidas_mm": {"alto": M["alto_total_con_tapa"], "ancho": M["ancho_maximo"], "fondo": M["fondo_maximo"], "tapa": M["tapa_diametro"],
                        "panel_ancho": M["panel_frontal_ancho"], "panel_alto": M["panel_frontal_alto"]},
         "colores": [{"id": k, "nombre": v["nombre"]} for k, v in F.items()]}
(R / "web" / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
