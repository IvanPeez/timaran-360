# Ibiza, 250 ml (`envase-08`)

Las fases y las metas son las de `BRIEF.md` en la raíz. Aquí va solo lo propio de este envase.

## El envase, según las fotos y el usuario
- **Cuerpo:** redondo, de PET lila transparente y pared delgada. La base sube en curva hasta el ancho máximo. Arriba tiene un escalón, una ranura, un aro y un hombro plano.
- **Tapa:** plástica, blanca y mate, un poco más ancha abajo. Es hueca, con un escalón por dentro.
- **Válvula:** blanca. Rosca con estrías, banda lisa y botón con la boquilla redonda al frente. Tubo translúcido curvo. Vacío.
- **Base:** disco de un lila más intenso, con relieve por dentro (fase 3).

## Pedido del usuario (31-12-2026)
El envase aparece con la tapa puesta y un botón pequeño la quita y la pone, para ver la válvula. `tapa` y `valvula` van como piezas separadas desde la fase 1; el botón se hace en la fase 6. Dentro del AR de iPhone la cambia un interruptor "Tapa" en el panel que está junto al envase.

## Estado
- Fase 1 (forma base): aprobada el 31-12-2026, `blender/envase_v01.blend`. Hojas en `renders/fase1/hoja_comparacion.png` y `hoja_formas.png`.
- Fase 2 (prueba del PET en AR): aprobada el 31-12-2026, `blender/envase_v02.blend`. Pared de 0,8 mm (estimada), con la que caben 252 ml. Unos 23.400 triángulos, GLB de 0,55 MB y USDZ de 0,79 MB, sin errores ni avisos en la validación. Hay un archivo con tapa y otro sin tapa, y el botón de la página de prueba cambia entre ellos. Hoja en `renders/fase2/hoja_comparacion.png`.
- Fase 3 (detalle): el usuario siguió con los colores el 31-12-2026 sin pedir cambios, `blender/envase_v03.blend`. Rosca de 68 estrías (contadas en la foto de arriba), banda con cordón, botón con apoyo para el dedo y boquilla, tubo hueco con funda, tapa hueca con escalón y piso que sube en el centro. Mallas cerradas y sin choques entre piezas; 58.052 triángulos: es la versión detallada, no la que va al celular. Hojas en `renders/fase3/`. Las marcas del molde de la base no se copian.
- Fase 4 (colores): aprobada el 31-12-2026, `blender/envase_v04.blend`. Rosado, rojo, lila y amarillo, todos con tapa y válvula blancas (`referencias/05-colores.webp`). La luz que deja pasar cada color está calibrada contra esa foto. Hojas en `renders/fase4/`. Con esa foto se corrigió el ancho del cuerpo de 53,1 a 54,7 mm: la tapa sobresale 2,1 mm por lado, igual en tres envases. `envase_v03.blend` conserva el ancho anterior.
- Fase 5 (versión liviana): aprobada el 31-12-2026, `blender/envase_v05.blend` y `export/aprobado_v05/`. 16 archivos: `ibiza_<color>` e `ibiza_<color>_sin-tapa`, en GLB y USDZ. Con tapa: 39.330 triángulos, GLB de 0,88 MB y USDZ de 1,26 MB. Sin tapa: 32.674, 0,74 MB y 1,06 MB. Texturas de 1024 px. GLB validados sin errores ni avisos. Los colores salen solos de `paso` y `paso_disco` (`piezas.color_capas`), con una cuenta para Android y otra para iPhone. Imágenes en `renders/fase5/`. Falta probar en AR en un celular.
- Fase 6 (página web, botón de la tapa y QR): aprobada y publicada en www.timaran.co/360 el 31-12-2026. El modelo no cambió: sigue siendo `envase_v05.blend`. Referencia y QR: `ibiza-250`. Sin la tapa, la página muestra solo el alto de 165 mm (hombro 125 + válvula 40): el ancho y el fondo de 59 mm son de la tapa. En iPhone hay un archivo más por color, `<color>_sin-tapa.usdz`, que abre sin tapa si la persona ya la quitó. Si Android abre la app de Google, ahí la tapa queda como estaba en la página. Nombres de colores provisionales: Rosado, Rojo, Lila y Amarillo.

## Por decidir
- [x] Encaje de la tapa: comprobado con `05-colores.webp`. Baja 13 mm por debajo del hombro y sobresale 2,1 mm por lado.
- [ ] Ancho del cuerpo: 54,7 mm, leído en `05-colores.webp`. Falta medirlo con calibrador.
- [ ] Base por debajo: el relieve se leyó desde arriba, a través del cuerpo; falta una foto por debajo.
- [ ] Nombres de los colores: rosado, rojo, lila y amarillo son provisionales.

## Regenerar la fase 1
```
blender -b --factory-startup --python envases/envase-08/scripts/02_camaras.py -- --envase envase-08 --escribir
blender -b --factory-startup --python envases/comun/redondo_01_forma.py -- --envase envase-08
blender -b envases/envase-08/blender/envase_trabajo.blend --python envases/comun/03_comparar.py -- --envase envase-08 --carpeta fase1
blender -b envases/envase-08/blender/envase_trabajo.blend --python envases/envase-08/scripts/04_render_fase1.py -- --envase envase-08
```

## Fase 2: crear y probar la muestra
```
blender -b --factory-startup --python envases/envase-08/scripts/10_muestra_pet.py -- --envase envase-08
blender -b --factory-startup --python envases/envase-08/scripts/12_comparar_muestra.py -- --envase envase-08
node envases/comun/servir_muestra.mjs envase-08 --wifi
```
El cuerpo es una malla con cuatro capas transparentes (`scripts/piezas.py`). Colores y opacidades en `materiales.json`.

## Regenerar la fase 3
```
blender -b --factory-startup --python envases/envase-08/scripts/20_detalle.py -- --envase envase-08
blender -b envases/envase-08/blender/envase_trabajo.blend --python envases/envase-08/scripts/21_render_detalle.py -- --envase envase-08
```
Con `--vistas frente,detalle_base` saca solo esas vistas.

## Regenerar la fase 4
Después de `20_detalle.py`:
```
blender -b --factory-startup --python envases/envase-08/scripts/06_camara_colores.py -- --envase envase-08
blender -b envases/envase-08/blender/envase_trabajo.blend --python envases/envase-08/scripts/30_materiales.py -- --envase envase-08
blender -b envases/envase-08/blender/envase_trabajo.blend --python envases/envase-08/scripts/31_render_colores.py -- --envase envase-08
```

## Regenerar la fase 5
```
blender -b --factory-startup --python envases/envase-08/scripts/41_exportar.py -- --envase envase-08
node envases/comun/optimizar.mjs envase-08 ibiza
blender -b --factory-startup --python envases/envase-08/scripts/43_revisar.py -- --envase envase-08
node envases/comun/servir_muestra.mjs envase-08 --wifi
```

## Regenerar la fase 6
```
node envases/comun/preparar_web.mjs envase-08 aprobado_v05 ibiza
cd web
npm run miniaturas
npm run derivados
npm run puntos
npm run qr -- https://www.timaran.co/360/
cd ..
blender -b --factory-startup --python envases/envase-08/scripts/45_revisar_panel.py -- --envase envase-08
```
`textura_intacta` va a mano en la ficha. El último paso simula los toques del panel de iPhone.
