# Bala, 30 ml (`envase-05`)

Las fases y las metas son las de `BRIEF.md` en la raíz. Aquí va solo lo propio de este envase.

## El envase, según las fotos
- **Vidrio:** cilindro transparente y liso, de base gruesa. El fondo interior sube en el centro y la base tiene estrías que salen del centro (fase 3).
- **Tapa:** cilindro con cúpula, metalizada y brillante, casi del mismo diámetro que el vidrio.
- **Interior:** válvula y tubo flexible translúcido, curvado. Vacío.
- **Colores de tapa:** dorado, azul, negro, morado, fucsia y plateado (`referencias/04-colores.webp`). En estos seis el vidrio es transparente.
- **Colores pintados** (pedidos el 30-12-2026, `referencias/05-pintados.jpg` y `06-pintados.jpg`): cuerpo opaco brillante en rosa viejo, celeste, naranja, turquesa y rosado; mate o satinado en azul marino, negro y café. Tapas de espejo (cobre, negra, dorado claro, bronce, cromo) y mate (plata, azul, naranja).

## Estado
- Fase 1 (forma base): aprobada con vidrio de 81 mm y tapa de 33 mm, `blender/envase_v01.blend`. Renders en `renders/fase1/`. Al ser redondo, el lado y la parte de atrás son iguales al frente.
- Tamaño: el 30-12-2026 el usuario lo subió de 114 a 120 mm de alto, en proporción, tras ponerlo en AR junto al envase real. `envase_v01.blend` conserva el de 114.
- Fase 2 (prueba de vidrio en AR): aprobada con 120 mm de alto, `blender/envase_v02.blend`. 7.482 triángulos, GLB de 0,85 MB y USDZ de 0,95 MB. Hoja en `renders/fase2/hoja_comparacion.png`. La primera versión usaba láminas radiales y el usuario vio líneas verticales: se quitaron. Ahora hay una pared exterior con tinte azul grisáceo y dos interiores claras (`reflejo_0` y `reflejo_1`), lisas, que marcan el borde y hacen resaltar el cristal.
- Fase 3 (detalle): aprobada, `blender/envase_v03.blend`. Válvula, tubo curvo, piso con el centro levantado y hoyo de 64 estrías en la base (cantidad estimada en la foto). El vidrio detallado tiene 45.056 triángulos: es la versión para hornear en la fase 5, no la que va al celular. Renders en `renders/fase3/`.
- Fase 4 (colores): aprobada, `blender/envase_v04.blend`. Seis tapas en `materiales.json`: dorado, azul, negro, morado, fucsia y plateado, medidas en `04-colores.webp` comparando cada una con la plateada. Vidrio transparente en todas. Renders en `renders/fase4/`; los colores también se revisaron en el visor web.
- Fase 5 (optimización): aprobada por el usuario, `blender/envase_v05.blend` y `export/aprobado_v05/`. Un GLB y un USDZ por color en `export/muestra/`: 15.202 triángulos, 1,45 MB y 1,57 MB. El abanico de la base es una pieza aparte (`estrias`) y el piso otra (`fondo`). Válvula y tubo van opacos. Renders en `renders/fase5/`.
- Ampliación de la fase 4 (ocho colores pintados): aprobada el 30-12-2026, `blender/envase_v06.blend`. Renders en `renders/fase4_pintados/`. Llevan una pieza `cuerpo` sin interior, con el canto de la base más redondo (`base_radio_pintado`, 3,2 mm, leído en las fotos).
- Ampliación de la fase 5 (archivos ligeros de los pintados): aprobada por el usuario el 30-12-2026, `blender/envase_v07.blend` y `export/aprobado_v07/` (los 14 colores; los seis transparentes son idénticos a los de `aprobado_v05`). Vidrio opaco y tapa, sin texturas: 8.250 triángulos, GLB de 0,15 MB y USDZ de 0,10 MB por color. Hoja en `renders/fase5/pintados_visor.jpg`.

## Por decidir
- [x] Nombres de los 14 colores: aceptados por el usuario el 30-12-2026. Los seis transparentes se llaman "Transparente, tapa …" para no confundirlos con los pintados.
- [ ] Cara de abajo de los pintados: no se ve en las fotos; hoy es lisa.
- [x] Altura de la unión entre tapa y vidrio: 85,3 mm (81 antes de escalar).
- [x] Medidas: el usuario aceptó el 30-12-2026 las actuales (alto 120 mm, vidrio 32,6 mm) sin medirlas con calibrador. Con regla el alto había dado 114 mm.
- [x] Nombre para la web y el QR: "Bala", decidido por el usuario el 30-12-2026.

## Regenerar la fase 1
```
blender -b --factory-startup --python envases/comun/redondo_02_camaras.py -- --envase envase-05 --escribir
blender -b --factory-startup --python envases/comun/redondo_01_forma.py -- --envase envase-05
blender -b envases/envase-05/blender/envase_trabajo.blend --python envases/comun/03_comparar.py -- --envase envase-05 --carpeta fase1
```

## Fase 2: crear y probar la muestra
```
blender -b --factory-startup --python envases/comun/redondo_10_muestra.py -- --envase envase-05
blender -b --factory-startup --python envases/comun/redondo_12_comparar.py -- --envase envase-05 --archivo bala_muestra --carpeta fase2
node envases/comun/servir_muestra.mjs envase-05 --wifi
```

## Regenerar la fase 3
```
blender -b --factory-startup --python envases/comun/redondo_20_detalle.py -- --envase envase-05
blender -b envases/envase-05/blender/envase_trabajo.blend --python envases/comun/redondo_21_render.py -- --envase envase-05
```
Con `--vistas foto_frente,base` saca solo esas vistas.

## Regenerar la fase 4
```
blender -b envases/envase-05/blender/envase_v03.blend --python envases/comun/redondo_30_colores.py -- --envase envase-05
```
Deja los seis materiales en `envase_trabajo.blend`. Con `--vistas fila,dorado` saca solo esas vistas.

Los pintados: la misma orden con `--vistas guardar,fila_pintados,foto_seis,foto_dos,celeste` (o cualquier otro color).

## Regenerar la fase 5
```
blender -b --factory-startup --python envases/comun/redondo_41_exportar.py -- --envase envase-05
node envases/comun/optimizar.mjs envase-05 bala
blender -b --factory-startup --python envases/comun/redondo_43_revisar_usdz.py -- --envase envase-05
```
Probar en el celular: `node envases/comun/servir_muestra.mjs envase-05 --wifi`. La página de prueba ya muestra los seis colores; los archivos `bala_muestra` de la fase 2 se retiraron.

Solo los pintados: `--colores rosa-viejo,azul-marino,negro-satinado,celeste,naranja,cafe,turquesa,rosado` en los dos scripts de Blender (con `--hoja iphone_pintados.png` en el segundo) y la misma lista como tercer dato de `optimizar.mjs`.

## Fase 6: web y QR
Hecha en el equipo del usuario el 30-12-2026 con los 14 colores, aprobada y publicada ese mismo día en www.timaran.co/360/ar/bala-30/. Falta probar el QR y la AR en un celular real. Capturas en `renders/fase6/`. Referencia en la dirección y en el QR: `bala-30`. No imprimir el QR hasta probarlo en un celular.

Desde la raíz: `node envases/comun/preparar_web.mjs envase-05 aprobado_v07 bala`. Luego, desde `web/`: `npm run miniaturas`, `npm run derivados`, `npm run puntos`, `npm run qr -- https://www.timaran.co/360/` y `npm run build`. La ficha lleva `textura_intacta`, como Cintura, para que el vidrio liso no salga moteado en iPhone. Con más de 6 colores, el panel de AR de iPhone usa dos filas de botones (`GRANDE` en `web/herramientas/panel-ar.mjs`).
