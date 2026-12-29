# Corrugado, 60 ml (`envase-03`)

Las fases y las metas son las de `BRIEF.md` en la raíz. Aquí va solo lo propio de este envase.

## El envase, según las fotos
- **Vidrio:** transparente. Bloque de caras planas que se ensancha un poco hacia la base, con esquinas de unos 3 mm. Base gruesa.
- **Relieve:** cuadrícula de cuadritos solo en la cara delantera (confirmado por el usuario), unas 15 columnas por 26 filas (paso de 2,9 × 3,1 mm, leído con `05_leer_relieve.py`). Las otras tres caras son lisas.
- **Boquilla:** abierta, con rosca. Sin tapa, válvula ni tubo.
- **Base:** marca pequeña en relieve que no se lee. No se modela.

## Estado
- Fase 1 (forma base): aprobada, `blender/envase_v01.blend`. Hoja con las seis vistas en `renders/fase1/hoja_comparacion.png`.
- Fase 2 (prueba de vidrio en AR): aprobada, `blender/envase_v02.blend`. 8 filas de cuadritos, sin rosca. 14.296 triángulos; GLB de 3,84 MB y USDZ de 4,47 MB. Mismo método que Rassas: la refracción va pintada en la textura. La cara trasera se pinta lisa y los cuadritos del frente se ven al fondo, a través del vidrio (`al_trasluz` en `relieve.py`).
- Fase 3 (detalle): aprobada, `blender/envase_v03.blend`. 26 × 15 cuadritos, rosca de unas dos vueltas con anillo, base con rebaje ovalado y hueco interior. Una sola pieza, `vidrio`. Unos 115.000 triángulos: es la versión detallada; la ligera sale en la fase 5. Hoja en `renders/fase3/hoja_comparacion.png`.
- Fase 4 (materiales y catálogo): aprobada, `blender/envase_v04.blend`. Cristal con tono verdoso en lo grueso, datos en `materiales.json`. Hojas en `renders/fase4/hoja_catalogo.png` y `hoja_comparacion.png`.
- Fase 5 (versión ligera): aprobada, `blender/envase_v05.blend` y `export/aprobado_v05/`. 44.166 triángulos, textura de 2048 px, GLB y USDZ por debajo de 5 MB. Se prueba en `export/muestra/`.
- Fase 6 (web y QR): aprobada. Capturas en `renders/fase6/`. Publicada en la página de prueba el 29-12-2026; falta probar el QR y la realidad aumentada en un celular real.
- Capacidad del modelo: 60,0 ml hasta el borde, con paredes estimadas.

## Por decidir
- [ ] Ancho y fondo de la base: las fotos dan 50,7 × 26,9 mm; falta medirlos.
- [ ] ¿Los cuadritos sobresalen? Se supone que sí y que los 26 mm de fondo los incluyen.
- [ ] Nombre comercial para la web.

## Regenerar la fase 1
```
blender -b --factory-startup --python envases/envase-03/scripts/01_forma_base.py -- --envase envase-03
blender -b envases/envase-03/blender/envase_trabajo.blend --python envases/comun/03_comparar.py -- --envase envase-03 --carpeta fase1
```
Si cambian las medidas o los puntos leídos en las fotos, antes: `02_camaras.py ... -- --envase envase-03 --escribir`.

## Fase 2: crear y probar la muestra
```
blender -b --factory-startup --python envases/envase-03/scripts/10_muestra_vidrio.py -- --envase envase-03
blender -b --factory-startup --python envases/envase-03/scripts/11_revisar_usdz.py -- --envase envase-03
node envases/comun/servir_muestra.mjs envase-03 --wifi
```
Abrir en el celular, en la misma wifi, la dirección "Network" que aparece y aceptar la advertencia del certificado. Se cierra con Ctrl + C.

## Regenerar la fase 3
`20_detalle.py` crea el modelo y `21_render_detalle.py --vista vidrio_frente,vidrio_atras` los renders al lado de cada foto.

## Regenerar la fase 4
Después de `20_detalle.py`: `30_materiales.py` pone el cristal y `31_render_catalogo.py` saca los renders (`comparar frente` o `catalogo catalogo_frente`).

## Regenerar la fase 5
Después de `30_materiales.py`: `41_exportar.py` crea el GLB y el USDZ, `node envases/comun/optimizar.mjs envase-03 corrugado` los optimiza y comprueba las metas, y `43_revisar_usdz.py` revisa el de iPhone.

## Regenerar la fase 6
Desde la raíz, `node envases/comun/preparar_web.mjs envase-03 aprobado_v05 corrugado`. Luego, desde `web/`: `npm run miniaturas`, `npm run derivados`, `npm run qr` y `npm run build`.
