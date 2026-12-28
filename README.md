# Timarán 360°

Envases de Distribuciones Timarán en 3D y realidad aumentada.

- `BRIEF.md`: modelo 3D. `PROJECT_BRIEF.md`: aplicación web. `CLAUDE.md`: reglas de trabajo.

## Estado (28 de diciembre de 2026)
- Modelo 3D: fases 1 a 5 aprobadas. Última versión: `blender/envase_v05.blend`, con seis colores.
- Página de prueba con colores, medidas y botón de AR: aprobada, en `web/`. Copia intacta en `export/aprobado_v05/`.
- Aplicación web: brief escrito, **pendiente de aprobación**. Lo siguiente es la fase W1 de `PROJECT_BRIEF.md`.
- Sin probar en AR: los colores nuevos en iPhone y todo en Android.
- Nada está publicado.

## Continuar en otro equipo
1. Instala Git, Node.js 22 o superior, Python 3 y Claude Code. Blender 5.1 o superior solo hace falta para cambiar el modelo.
2. Descarga el proyecto: `gh repo clone IvanPeez/timaran-360`
3. Abre la carpeta en Claude Code y escribe: "Lee README.md, CLAUDE.md y PROJECT_BRIEF.md y dime en qué vamos."

Ver la página actual: `python -m http.server 8792 --bind 127.0.0.1 --directory web` y abrir http://127.0.0.1:8792

Antes de empezar a trabajar: `git pull`. Al terminar: guardar los cambios con un commit y `git push`. Los archivos `.blend` no se pueden combinar, así que conviene no editarlos en los dos equipos a la vez.

## Regenerar los modelos
Con `blender` apuntando al ejecutable, desde la raíz del proyecto:

```
blender -b --factory-startup --python scripts/20_detalle.py
blender -b blender/envase_trabajo.blend --python scripts/30_materiales.py
blender -b blender/envase_trabajo.blend --python scripts/40_hornear.py -- azul      (y rosa, cristal, humo)
blender -b --factory-startup --python scripts/41_exportar.py
python scripts/42_preparar_web.py
```

El paso 40 crea unos 280 MB en `export/final/`, que no se suben al repositorio. Los colores y materiales están en `scripts/materiales.json` y las medidas en `medidas.json`.
