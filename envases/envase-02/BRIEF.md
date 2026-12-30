# Rassas, 110 ml (`envase-02`)

Las fases y las metas son las de `BRIEF.md` en la raíz. Aquí va solo lo propio de este envase.

## El envase, según las fotos
- **Vidrio:** transparente y liso. De frente, rectángulo alto de lados algo abombados y esquinas redondeadas, más amplias abajo. Caras delantera y trasera más gruesas al centro que en el borde lateral (27 mm medidos a media altura). Base gruesa, con una huella de apoyo de esquinas redondeadas.
- **Tapa:** cono negro metalizado brillante, más angosto abajo. Cara superior lisa.
- **Cordón:** trenzado, del mismo color de la tapa, 4 vueltas en espiral. Baja hacia el lateral derecho (+X), donde remata en una "S".
- **Interior:** válvula y tubo translúcido curvo, que de frente baja hacia la izquierda. En las fotos está vacío.

## Estado
- Fase 1 (forma base): cerrada con los valores actuales, `blender/envase_v01.blend`.
- Fase 2 (prueba de vidrio en AR): aprobada, `blender/envase_v02.blend`. Vidrio pintado en la textura; la refracción en vivo se descartó porque en el visor sale blanca.
- Fase 3 (detalle): aprobada, `blender/envase_v03.blend`. La tapa tiene unos 176.000 triángulos: es la versión detallada para hornear el relieve en la fase 5.
- Fase 4 (materiales): aprobada, `blender/envase_v04.blend`. Cuatro colores en `materiales.json`: transparente, dorado espejo, rojo degradado a negro translúcido y negro brillante.
- Fase 5 (optimización): aprobada, `blender/envase_v05.blend` y `export/aprobado_v05/`. Entre 21.540 y 23.356 triángulos; GLB de 2,87 MB como máximo y USDZ de 3,13 MB.
- Fase 6 (web y QR): aprobada tras abrirla en un iPhone. El modelo no cambió: la última versión sigue siendo `blender/envase_v05.blend`. Publicada el 29-12-2026 en www.timaran.co/360/ar/rassas-110/ y en la página de prueba.
- Capacidad: 110 ml, confirmada por el usuario. La cavidad del modelo da 88 ml con el grosor de pared que se ve en las fotos; no cambia las medidas de afuera.

## Por decidir
- [x] Alto total: 135 mm (decisión de Timarán; las fotos sugieren unos 131).
- [x] Fondo: medido 27 mm a media altura y 26 arriba, y así está el modelo. Las fotos sugieren unos 30 y 27 (`en_fotos` en `medidas.json`).
- [x] Colores: los cuatro de la fase 4, dados por el usuario con fotos (`07-dorado.jpg`, `08-rojo-negro.jpg`).

## Regenerar la fase 1
```
blender -b --factory-startup --python envases/envase-02/scripts/01_forma_base.py -- --envase envase-02
blender -b envases/envase-02/blender/envase_trabajo.blend --python envases/comun/03_comparar.py -- --envase envase-02 --carpeta fase1
```
Si cambian las medidas o los puntos leídos en las fotos, antes: `02_camaras.py ... -- --envase envase-02 --escribir`.

## Probar la muestra en el celular
```
node envases/comun/servir_muestra.mjs envase-02 --wifi
```
Abrir en el celular, en la misma wifi, la dirección "Network" que aparece y aceptar la advertencia del certificado. Se cierra con Ctrl + C.

## Regenerar la fase 3
`20_detalle.py` crea el modelo y `21_render_detalle.py` los renders. Los puntos de la S y del tubo salen de `05_leer_detalle.py`.

## Regenerar la fase 4
Después de `20_detalle.py`: `30_materiales.py` aplica los materiales y `31_render_catalogo.py` saca los renders (`comparar <vista>` o `catalogo <vista>`; con `--color dorado`, `rojo` o `negro`). `32_hoja_colores.py` arma las hojas comparativas.

## Colores en el celular (prueba)
`33_muestra_colores.py --color <transparente|dorado|rojo|negro>` crea `export/muestra/rassas_<color>.glb` y `.usdz`. Es una versión de prueba; la definitiva es la fase 5.

Fase 5, después de `30_materiales.py`:

1. `41_exportar.py --color <color>` (sobre `envase_trabajo.blend`) crea los archivos en `export/final/`. El trenzado va en una textura de relieve que se repite.
2. `node envases/comun/optimizar.mjs envase-02 rassas` los optimiza, comprueba las metas y los copia a `export/muestra/`.
3. `43_revisar_usdz.py` reimporta los USDZ y comprueba piezas, medidas y texturas.
