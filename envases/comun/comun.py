"""Rutas y medidas de un envase nuevo. Se elige con --envase <id>. Las medidas salen de su medidas.json (mm) y se devuelven en metros."""
import json, sys
from pathlib import Path

if "--envase" not in sys.argv: sys.exit("Falta --envase <id>, por ejemplo --envase envase-02")
ID = sys.argv[sys.argv.index("--envase") + 1]
ENV = Path(__file__).resolve().parent.parent / ID          # carpeta del envase: todo se lee y se escribe ahi
MM = 0.001
if not (ENV / "medidas.json").is_file(): sys.exit(f"No existe {ENV / 'medidas.json'}")
_D = json.loads((ENV / "medidas.json").read_text(encoding="utf-8"))


def crudo(clave): return _D[clave]["valor"]


def m(clave): return crudo(clave) * MM
