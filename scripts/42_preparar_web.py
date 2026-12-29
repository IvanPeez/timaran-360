"""Optimiza y valida los GLB con gltf-transform y deja los modelos y las medidas listos en web/.
Uso: python scripts/42_preparar_web.py [--envase envase-02] [--solo-datos]   (despues de 41_exportar.py; --solo-datos no toca los modelos)"""
import json, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
R = Path(__file__).resolve().parent.parent
ENVASE = sys.argv[sys.argv.index("--envase") + 1] if "--envase" in sys.argv else "envase-01"                                     # identificador en la web: carpeta de modelos, archivo de datos y enlace del QR
FIN, MOD = R / "export" / "final", R / "web" / "public" / "modelos" / ENVASE; MOD.mkdir(parents=True, exist_ok=True)
F = json.loads((R / "scripts" / "materiales.json").read_text(encoding="utf-8"))["variantes"]
M = {k: v["valor"] for k, v in json.loads((R / "medidas.json").read_text(encoding="utf-8")).items() if isinstance(v, dict) and "valor" in v}
NPX = [shutil.which("npx"), "--yes", "@gltf-transform/cli@4"]
NO = [x for k in ("compress", "texture-compress", "simplify", "join", "flatten", "instance", "palette", "weld") for x in (f"--{k}", "false")]


def uno(c):
    o, d = FIN / f"envase_{c}_android.glb", MOD / f"{c}.glb"
    subprocess.run([*NPX, "optimize", str(o), str(d), *NO], check=True, capture_output=True)
    t = subprocess.run([*NPX, "validate", str(d)], capture_output=True, text=True, encoding="utf-8").stdout
    shutil.copyfile(FIN / f"envase_{c}_ios.usdz", MOD / f"{c}.usdz")
    return c, "No errors found" in t and "No warnings found" in t, *(round((MOD / f"{c}.{e}").stat().st_size/1e6, 2) for e in ("glb", "usdz"))


if "--solo-datos" not in sys.argv:
  with ThreadPoolExecutor(3) as ex:
    for r in ex.map(uno, F): print("OK" if r[1] else "FALLO", r[0], "GLB MB", r[2], "USDZ MB", r[3])
ficha = R / "web" / "src" / "content" / "envases" / f"{ENVASE}.json"      # conserva nombre, orden y muestra, que se editan a mano
d = json.loads(ficha.read_text(encoding="utf-8")) if ficha.exists() else {"nombre": ENVASE, "orden": len(list(ficha.parent.glob("*.json"))) + 1}
d["medidas_mm"] = {"alto": M["alto_total_con_tapa"], "ancho": M["ancho_maximo"], "fondo": M["fondo_maximo"], "tapa": M["tapa_diametro"],
                   "panel_ancho": M["panel_frontal_ancho"], "panel_alto": M["panel_frontal_alto"]}
if "capacidad_ml" in M: d["capacidad_ml"] = M["capacidad_ml"]
previos = {c["id"]: c for c in d["colores"]}
d["colores"] = [{**previos.get(k, {}), "id": k, "nombre": v["nombre"]} for k, v in F.items()]
ficha.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("OK datos", ficha.name, len(d["colores"]), "colores")
sinmuestra = [c["id"] for c in d["colores"] if "muestra" not in c]
if sinmuestra: print("FALTA escribir a mano la muestra (tapa, parte alta, parte baja) de:", ", ".join(sinmuestra))
subprocess.run([shutil.which("node"), "herramientas/miniaturas.mjs"], cwd=R / "web", check=True)
