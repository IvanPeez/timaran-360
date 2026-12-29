# Cintura, 30 ml (`envase-04`)

Las fases y las metas son las de `BRIEF.md` en la raíz. Aquí va solo lo propio de este envase.

## El envase, según las fotos
- **Vidrio:** transparente y liso. Los lados se curvan hacia adentro y se vuelven a abrir abajo; de lado la curva es más suave. Base gruesa.
- **Boquilla:** abierta, con rosca. El hombro sube un poco hacia ella. Sin tapa, válvula ni tubo.
- **Base:** borde de puntitos en relieve (fase 3) y una marca que no se lee (no se modela).

## Estado
- Fase 1 (forma base): aprobada con 85 mm de alto (`blender/envase_v01.blend`). Renders en `renders/fase1/`.
- Orden: `02_camaras.py --escribir`, `01_forma_base.py`, `envases/comun/03_comparar.py --carpeta fase1`.
- Fase 2 (prueba de vidrio en AR): aprobada, `blender/envase_v02.blend`. Vidrio liso, sin rosca ni puntitos. 12.108 triángulos; GLB de 2,64 MB y USDZ de 3,7 MB. Hoja en `renders/fase2/hoja_comparacion.png`.
- Fase 3 (detalle): aprobada, `blender/envase_v03.blend`. Rosca de casi dos vueltas con anillo, base con rebaje ovalado, 58 puntitos y 4 cuadritos de esquina, y hueco con piso y techo arqueados. Una sola pieza, `vidrio`. 82.764 triángulos: es la versión detallada; la ligera sale en la fase 5. Hoja en `renders/fase3/hoja_comparacion.png`.
- Fase 4 (materiales y catálogo): aprobada, `blender/envase_v04.blend`. Cristal casi neutro, con ondulación leve y grano en la base; datos en `materiales.json`. Hojas en `renders/fase4/hoja_catalogo.png` y `hoja_comparacion.png`.
- Fase 5 (versión ligera): aprobada, `blender/envase_v05.blend` y `export/aprobado_v05/`. 25.044 triángulos, GLB 3,13 MB, USDZ 3,68 MB, textura de 2048 px. Falta probarla en AR en un celular real.
- Fase 6 (web y QR): aprobada. Capturas en `renders/fase6/`. Publicada en la página de prueba el 29-12-2026; falta probar el QR y la realidad aumentada en un celular real.
- El hueco se leyó en las fotos y se ajustó a la capacidad: 30,1 ml hasta el hombro, 31,3 ml hasta el borde.

## Por decidir
- [x] **Alto total:** se queda en 85 mm por decisión del usuario. Las fotos encajan mejor con unos 81 mm (`renders/fase1/altura_85_y_81.png`: en cada pareja, 85 a la izquierda y 81 a la derecha), así que el contorno no calza del todo con ellas.
- [ ] Ancho y fondo de la base: falta medirlos.
- [ ] Nombre comercial para la web.

## Fase 2: crear y probar la muestra
```
blender -b --factory-startup --python envases/envase-04/scripts/10_muestra_vidrio.py -- --envase envase-04
blender -b --factory-startup --python envases/envase-04/scripts/11_revisar_usdz.py -- --envase envase-04
blender -b --factory-startup --python envases/envase-04/scripts/12_comparar_muestra.py -- --envase envase-04
node envases/comun/servir_muestra.mjs envase-04 --wifi
```

## Regenerar la fase 3
`20_detalle.py` crea el modelo y `21_render_detalle.py --vista vidrio_frente,vidrio_base` los renders al lado de cada foto.

## Regenerar la fase 4
Después de `20_detalle.py`: `30_materiales.py` pone el cristal y `31_render_catalogo.py` saca los renders (`comparar frente` o `catalogo catalogo_frente`).

## Regenerar la fase 5
Después de `30_materiales.py`: `41_exportar.py` (con `--reusar` no repite las fotos), `node envases/comun/optimizar.mjs envase-04 cintura`, `43_revisar_usdz.py` y `12_comparar_muestra.py --final`. Al aprobar, `44_guardar_ar.py --salida envase_v05.blend`.

## Regenerar la fase 6
Desde la raíz, `node envases/comun/preparar_web.mjs envase-04 aprobado_v05 cintura`. Luego, desde `web/`: `npm run miniaturas`, `npm run derivados`, `npm run qr` y `npm run build`. La ficha lleva `textura_intacta`: evita que el vidrio liso salga moteado en iPhone.
