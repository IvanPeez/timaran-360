"""Desenrolla cada foto sobre la superficie sin puntas y sobre la tapa, para leer filas, columnas y hoyuelos sin perspectiva.
Deja renders/lectura/*.png: 20 px por mm; la marca roja senala cada 5 mm de arco desde el centro de la cara y cada 5 mm de alto.
Uso: blender -b --factory-startup --python envases/envase-07/scripts/05_desenrollar.py -- --envase envase-07"""
import importlib.util, json, sys
from pathlib import Path
import bpy
import numpy as np
AQUI = Path(__file__).resolve().parent
_e = importlib.util.spec_from_file_location("forma07", AQUI / "01_forma_base.py"); F = importlib.util.module_from_spec(_e); _e.loader.exec_module(F)
from comun import ENV, crudo
f = F.forma; MM = f.MM; SAL = ENV / "renders" / "lectura"; SAL.mkdir(parents=True, exist_ok=True); K = 20
CAM = json.loads((ENV / "camaras.json").read_text(encoding="utf-8"))
CENTRO = {"frente": -np.pi/2, "atras": np.pi/2, "lado_izquierdo": np.pi, "lado_derecho": 0}
p = f.TIPO[::-1].copy(); p[0, 1:] = f.A, f.B, f.N


def leer(n):
    i = bpy.data.images.load(str(ENV / "referencias" / n)); i.colorspace_settings.name = "Non-Color"; w, h = i.size
    return np.array(i.pixels[:], np.float32).reshape(h, w, 4)[::-1]


def muestra(foto, c, X):
    q = X - np.array(c["pos_mm"]); z = q @ c["frente"]
    x = 450 + c["focal_px"]*(q @ c["derecha"])/z; y = 800 - c["focal_px"]*(q @ c["arriba"])/z
    x, y = np.clip(x, 0, 898.9), np.clip(y, 0, 1598.9); i, j = x.astype(int), y.astype(int); u, v = (x - i)[..., None], (y - j)[..., None]
    return (foto[j, i]*(1-u) + foto[j, i+1]*u)*(1-v) + (foto[j+1, i]*(1-u) + foto[j+1, i+1]*u)*v


def guardar(a, n):
    h, w = a.shape[:2]; a = a.copy(); a[..., 3] = 1
    for x in range(w//2 % (5*K), w, 5*K): a[:14, x-1:x+1] = a[-14:, x-1:x+1] = (1, 0, 0, 1)
    a[:26, w//2-1:w//2+1] = (1, 0, 0, 1)
    for y in range(0, h, 5*K): a[h-1-y-1:h-y, :14] = a[h-1-y-1:h-y, -14:] = (1, 0, 0, 1)
    i = bpy.data.images.new("x", w, h); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(a[::-1].ravel().astype(np.float32)); i.filepath_raw = str(SAL / f"{n}.png"); i.file_format = "PNG"; i.save()


# angulo segun el arco de la planta del cuerpo
t = np.linspace(-np.pi, 2*np.pi, 60001); x, y = f.curva(t, f.A/MM, f.B/MM, f.N); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
for n, c0 in CENTRO.items():
    foto = leer(CAM[n]["foto"]); ancho = 26 if n in ("frente", "atras") else 17
    d = np.arange(-ancho*K, ancho*K)/K; a = np.interp(np.interp(c0, t, s) + d, s, t); z = np.arange(66*K)[::-1]/K
    sa, sb, ex = (np.where(z*MM < p[0, 0], p[0, k], np.interp(z*MM, p[:, 0], p[:, k])) for k in (1, 2, 3))
    G = [np.column_stack([*(q/MM for q in f.curva(a, sa[i], sb[i], ex[i])), np.full_like(a, z[i])]) for i in range(len(z))]
    guardar(muestra(foto, CAM[n], np.array(G)), f"cuerpo_{n}")
    R, zt = crudo("tapa_diametro")/2, crudo("alto_total_con_tapa"); d = np.arange(-17*K, 17*K)/K; a = c0 + d/R; z = np.arange(crudo("tapa_alto")*K)[::-1]/K + zt - crudo("tapa_alto")
    A_, Z_ = np.meshgrid(a, z); guardar(muestra(foto, CAM[n], np.stack([R*np.cos(A_), R*np.sin(A_), Z_], -1)), f"tapa_{n}")
print("OK", SAL)
