# Envase AR

Modelo 3D de un envase de perfume, mostrado a clientes en realidad aumentada desde una web con QR.
Responde siempre en español. Lee `BRIEF.md` antes de modelar y mira `referencias/` antes de cada fase.

## Reglas
- Trabaja UNA fase a la vez (ver `BRIEF.md`). Al terminar, muestra renders y espera mi aprobación. No adelantes la siguiente.
- Escribe y borra solo dentro de esta carpeta. El conector ejecuta código en mi equipo: nunca toques archivos fuera de ella.
- Todas las medidas salen de `medidas.json`. No escribas medidas fijas en los scripts.
- Si una medida tiene `"confirmado": false`, avísame al inicio de la fase 1 y pídeme el dato real.
- Modela con scripts de Python en `scripts/`, repetibles de principio a fin. El `.blend` se regenera desde ellos.
- Guarda una versión `blender/envase_vNN.blend` al aprobar cada fase. No sobrescribas versiones aprobadas.
- Compara cada render con la foto del mismo ángulo y dime qué diferencias quedan.
- No inventes logos, textos ni etiquetas.

## Convenciones técnicas
- Blender 5.1 o superior. Unidades métricas: 1 unidad = 1 m (el envase mide cerca de 0,11 m).
- Origen en el centro de la base, apoyado en Z = 0. Frente hacia -Y. Transformaciones aplicadas antes de exportar.
- Objetos separados: `vidrio`, `tapa`, `valvula`, `tubo`, `liquido` (si aplica), `etiqueta` (si aplica).
- Dos variantes de material: `android` (GLB, puede usar transmisión) y `ios` (USDZ, sin refracción: opacidad y brillos simulados en textura).
- Metas para AR: GLB menor de 5 MB, menos de 60.000 triángulos, texturas de 2048 px como máximo.
- Optimiza con `npx @gltf-transform/cli`. No comprimas con Draco ni KTX2 sin probar antes en un Android real.
- Web: `<model-viewer>` con `ar`, `ar-scale="auto"` (abre a tamaño real; se puede cambiar y se muestra el porcentaje), `src` (GLB) e `ios-src` (USDZ). La cámara y el AR exigen HTTPS.

## Carpetas
`referencias/` fotos · `scripts/` Python de Blender · `blender/` archivos .blend · `renders/` imágenes · `export/` GLB y USDZ · `web/` página

# Aplicación web Timarán 360°

Lineamientos completos en `PROJECT_BRIEF.md`. Las reglas de arriba siguen vigentes.

## Stack y comandos
- Astro + TypeScript y `<model-viewer>`. Las animaciones usan CSS y las funciones del navegador; GSAP se retiró en W6 porque no se usaba. Vive en `web/`.
- Desarrollo: `npm run dev` · Compilar: `npm run build` · Revisar lo compilado: `npm run preview`.
- Modelos y medidas llegan desde `scripts/42_preparar_web.py`; no se copian a mano.

## Instalación inicial (fase W1, con aprobación)
- `npm create astro@latest`, `npm i @google/model-viewer`.
- Skills del proyecto: `npx skills add emilkowalski/skills` · `npx skills add pbakaus/impeccable` · `npx skills add blader/humanizer`.
- `npx -y skills add guillaumemeyer/watermarks-remover --skill remove-ai-marks --agent claude-code`: necesita su servicio activo (`docker compose up -d` o `make serve`). Se usa antes de publicar.

- Modern Web Guidance se consulta sin instalar: `npx -y modern-web-guidance@latest search "tema" --telemetry=false`.
- **No instalar `design-taste-frontend` (taste-skill):** el registro skills.sh la marca como riesgo critico (posible malware). Se retiro el 28-12-2026 sin ejecutarla.

## Reglas web
- Una fase W a la vez; mostrar capturas de celular y escritorio y esperar aprobación.
- No publicar ni tocar timaran.co sin aprobación expresa.
- Usar los tokens del brief; no escribir colores ni tamaños sueltos.
- Primero celular. Animar solo `transform` y `opacity`. Respetar `prefers-reduced-motion`.
- Cada panel cumple una función. No mostrar opciones que todavía no existen.
- No inventar envases, precios, capacidades ni textos de producto.
- Antes de cerrar cada fase: Emil (movimiento), Impeccable (jerarquía) y Humanizer (textos). Consultar Modern Web Guidance antes de usar APIs modernas de CSS o JS.
