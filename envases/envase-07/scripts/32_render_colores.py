"""Fase 4: renders de catalogo de todos los colores de materiales.json, de frente y en tres cuartos. No guarda el .blend.
Uso: blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/32_render_colores.py -- --envase envase-07 [color ...]"""
import json, sys
from pathlib import Path
from mathutils import Vector
AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
import vale
R = vale.cargar("31_render_catalogo.py", {              # solo se aprovecha el estudio (fondo, camara y luces); los renders se hacen aqui
    'ARG = sys.argv[sys.argv.index("--") + 1:]': 'ARG = ["catalogo", "ninguna"]',
    '(AQUI / "camaras.json")': '(RAIZ / "camaras.json")',
    'AQUI / "30_materiales.py"': f'Path({str(AQUI)!r}) / "30_materiales.py"'}, "estudio")
M = R.mats(); todos = json.loads(M.FICHA.read_text(encoding="utf-8"))["variantes"]
pedidos = [x for x in sys.argv if x in todos] or list(todos); SAL = R.SAL / "colores"; SAL.mkdir(exist_ok=True); R.sc.cycles.samples = 160
VISTAS = (("frente", (0, -.62, .10), (0, 0, .050)), ("tres_cuartos", (.34, -.50, .20), (0, 0, .048)))
for color in pedidos:
    M.variante(color)
    for n, pos, a in VISTAS:
        for x in [x for x in R.bpy.data.objects if x.type == "LIGHT"]: R.bpy.data.objects.remove(x)
        h = Vector((-pos[0], -pos[1], 0)).normalized(); l = Vector((h.y, -h.x, 0)); z = lambda a, b, c: tuple(h*a + l*b + Vector((0, 0, c)))
        R.luz(z(-.12, -.36, .20), .1, 1.3, forma=(.10, .45)); R.luz(z(-.02, .38, .20), .1, .8, forma=(.07, .45)); R.luz(z(.35, 0, .55), .3, 2.2)
        R.cam.location = pos; R.cd.lens = 150; R.cam.rotation_euler = (Vector(a) - R.cam.location).to_track_quat("-Z", "Y").to_euler()
        R.render(SAL / f"{color}_{n}.png", 800, 1000); print("OK", color, n)
