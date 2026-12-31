# Vale, 50 ml (`envase-07`)

Las fases y las metas son las de `BRIEF.md` en la raíz. Aquí va solo lo propio de este envase. Es de la misma familia que Vale de 100 ml (`envase-01`), con otra planta, otra ventana y otro número de puntas.

## El envase, según las fotos
- **Vidrio:** planta casi elíptica (el de 100 ml es más rectangular). 18 columnas de puntas y 10 filas, más 2 filas en el hombro.
- **Ventana:** cara lisa al frente, casi al ras y con una curva suave. Ocupa la altura de 3 filas: queda 1 fila de puntas encima, sin contar el hombro, y 6 debajo.
- **Color:** azul violáceo arriba que se degrada a transparente abajo.
- **Tapa:** cilindro negro brillante con 6 filas de hoyuelos y 21 en la cara superior (1, 7 y 13), como la del de 100 ml.
- **Interior:** tubo translúcido inclinado. En las fotos está vacío. En la base se ve una marca del molde; no se copia.

## Estado
- Fase 1 (forma base): aprobada el 31-12-2026, `blender/envase_v01.blend`. Ancho aprobado: 53 mm.
- Fase 2 (prueba de vidrio en AR): aprobada el 31-12-2026, `blender/envase_v02.blend`. Bloque con la planta, las 10 filas y las 18 columnas, sin hombro, ventana ni tapa. 1.912 triángulos, GLB de 1,99 MB y USDZ de 1,88 MB. Hoja en `renders/fase2/hoja_comparacion.png`. Falta probarla en un celular (queda para la fase 5).
- Fase 3 (detalle): aprobada el 31-12-2026, `blender/envase_v03.blend`. 18 columnas (6 delante, 6 detrás y 3 en cada lado), 10 filas de pirámides y 2 del hombro; 120 hoyuelos al lado y 21 arriba. La ventana sigue la curva del vidrio y corta por la mitad las pirámides de sus lados. Capacidad del modelo: 49,3 ml. 37.004 triángulos. Hojas en `renders/fase3/`.
- Fase 4 (materiales): aprobada el 31-12-2026, `blender/envase_v04.blend`. Vidrio azul degradado y tapa negra brillante; datos en `materiales.json`, con el tono calibrado por alturas contra las fotos de frente y de atrás. Vacío y sin logo. Hojas en `renders/fase4/`.
- Fase 5 (versión liviana): aprobada el 31-12-2026, `blender/envase_v05.blend` y `export/aprobado_v05/`. 21.316 triángulos, GLB de 3,17 MB, USDZ de 3,44 MB y textura de 2048 px; sin errores ni avisos en la validación. Borde y costados de la ventana reforzados en la textura. Hoja en `renders/fase5/hoja_visor.png`. Falta probarla en AR en un celular real.
- Fase 6 (web y QR): aprobada el 31-12-2026. Está publicado como "Vale", 50 ml, con siete colores y la referencia `vale-50`; los modelos salen de `export/aprobado_v07/`. La ficha muestra el fondo medido, 35 mm. QR en `export/qr/www.timaran.co_360/vale-50.*`. Capturas en `renders/fase6/hoja_web.png`. Publicado en www.timaran.co/360 el 31-12-2026. Falta probarlo en un celular real.
- Fase 4, colores nuevos: aprobados el 31-12-2026, `blender/envase_v06.blend`. Siete colores en `materiales.json`; renders con `scripts/32_render_colores.py` y hoja en `renders/fase4/hoja_colores.png`.
- Fase 5, colores nuevos: aprobados el 31-12-2026, `blender/envase_v07.blend` y `export/aprobado_v07/`. GLB de 0,72 a 3,34 MB, USDZ de 1,22 a 4,63 MB y 21.316 triángulos o menos. Hoja en `renders/fase5/hoja_colores.png`.

## Por decidir
- [x] Ancho: 53 mm, aprobado con la fase 1 (las fotos sugieren unos 56 entre puntas).
- [ ] Fondo: medido 35 mm, y así está a la altura de la ventana. De punta a punta, por encima o por debajo de ella, las fotos dan 36,4.
- [x] Colores: siete. Los seis del Vale de 100 ml (azul, negro, rosa, cristal con tapa dorada, cristal con tapa plateada y humo) y cristal con tapa rose gold (decisión del usuario, 31-12-2026; antes era solo azul).

## Regenerar la fase 1
```
blender -b --factory-startup --python envases/envase-07/scripts/02_camaras.py -- --envase envase-07 --escribir
blender -b --factory-startup --python envases/envase-07/scripts/01_forma_base.py -- --envase envase-07
blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/comun/03_comparar.py -- --envase envase-07 --carpeta fase1
```
`01_forma_base.py` usa el generador de Vale de 100 ml (`scripts/01_forma_base.py`) con las medidas de esta carpeta.

## Fase 2: crear y probar la muestra
```
blender -b --factory-startup --python envases/envase-07/scripts/10_muestra_vidrio.py -- --envase envase-07
blender -b --factory-startup --python envases/comun/redondo_12_comparar.py -- --envase envase-07 --archivo vale50_muestra --carpeta fase2
node envases/comun/servir_muestra.mjs envase-07 --wifi
```
La muestra usa la de Vale de 100 ml (`scripts/10_muestra_vidrio.py`) con las medidas y el degradado de este envase.

## Regenerar la fase 3
```
blender -b --factory-startup --python envases/envase-07/scripts/20_detalle.py -- --envase envase-07
blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/comun/03_comparar.py -- --envase envase-07 --carpeta fase3
blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/21_render_detalle.py -- --envase envase-07
```
Las filas y columnas se leyeron con `05_desenrollar.py`, que aplana cada foto sobre el envase. `20_detalle.py` usa el generador de Vale de 100 ml y avisa si ese archivo cambia.

## Regenerar la fase 4
Después de `20_detalle.py`:
```
blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/30_materiales.py -- --envase envase-07
blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/31_render_catalogo.py -- --envase envase-07 comparar
blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/31_render_catalogo.py -- --envase envase-07 catalogo
```

## Regenerar la fase 5
Después de `30_materiales.py`:
```
blender -b envases/envase-07/blender/envase_trabajo.blend --python envases/envase-07/scripts/40_hornear.py -- --envase envase-07 azul      (y rosa, humo, cristal)
blender -b --factory-startup --python envases/envase-07/scripts/41_exportar.py -- --envase envase-07
node envases/comun/optimizar.mjs envase-07 vale50
blender -b --factory-startup --python envases/comun/redondo_12_comparar.py -- --envase envase-07 --archivo vale50_azul --carpeta fase5
```
`vale.py` ejecuta los scripts de Vale de 100 ml con los datos de este envase y avisa si esos archivos cambian.

## Regenerar la fase 6
```
node envases/comun/preparar_web.mjs envase-07 aprobado_v07 vale50
cd web
npm run miniaturas
npm run derivados
npm run puntos
npm run qr -- https://www.timaran.co/360/
npm run build
```
