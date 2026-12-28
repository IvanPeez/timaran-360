"""Rutas y medidas compartidas. Todas las medidas salen de medidas.json (mm) y se devuelven en metros."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MM = 0.001
_D = json.loads((RAIZ / "medidas.json").read_text(encoding="utf-8"))


def crudo(clave):
    return _D[clave]["valor"]


def m(clave):
    return crudo(clave) * MM
