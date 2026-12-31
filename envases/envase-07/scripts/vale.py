"""Ejecuta un script de Vale de 100 ml con los datos de este envase, cambiando solo los textos indicados. No toca los archivos de Vale."""
import sys, types
from pathlib import Path
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "comun"))
import comun
comun.RAIZ = comun.ENV                        # lee y guarda en la carpeta de este envase


def cargar(archivo, cambios, nombre="generador_vale"):
    ruta = AQUI.parents[2] / "scripts" / archivo; codigo = ruta.read_text(encoding="utf-8")
    for a, b in cambios.items():               # b puede ser (texto, veces que debe aparecer)
        b, n = b if isinstance(b, tuple) else (b, 1)
        assert codigo.count(a) == n, f"cambio {archivo} de Vale: {a} no aparece {n} veces"
        codigo = codigo.replace(a, b)
    m = types.ModuleType(nombre); m.__file__ = str(ruta); sys.modules[nombre] = m if nombre != "__main__" else sys.modules["__main__"]
    exec(compile(codigo, str(ruta), "exec"), m.__dict__); return m


def atlas():
    """Reparto de la textura para 18 columnas y la ventana de este envase. Queda disponible como modulo atlas."""
    if "atlas" in sys.modules: return sys.modules["atlas"]
    return cargar("atlas.py", {
        'AQUI / "20_detalle.py"': f'Path({str(AQUI)!r}) / "20_detalle.py"',
        "_e.loader.exec_module(D)": "_e.loader.exec_module(D); D = D.V",
        "T_AN, T_AL, SEP = 186, 880, 3": "T_AN, T_AL, SEP = 227, 880, 3",
        "((j % 11)*T_AN + SEP, (j//11)*T_AL + SEP)": "((j % 9)*T_AN + SEP, (j//9)*T_AL + SEP)",
        "for z in (D.FZ[4], D.FZ[7])": "for z in (D.FZ[6], D.FZ[9])"}, "atlas")
