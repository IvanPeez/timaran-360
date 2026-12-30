# Cartier, 30 ml (`envase-06`)

Las fases y las metas son las de `BRIEF.md` en la raíz. Aquí va solo lo propio de este envase.

## El envase, según las fotos
- **Vidrio:** cilindro transparente y liso, de base gruesa, muy parecido al Bala.
- **Tapa:** metalizada, con dos discos anchos, un cuello entre ellos y un remate más angosto con borde. Queda una separación pequeña sobre el vidrio.
- **Interior:** válvula y tubo flexible translúcido, curvado. Vacío.
- **Colores de tapa:** dorado, azul, negro, fucsia, morado y plateado (`referencias/04-colores.webp`), con el vidrio transparente.
- **Colores pintados** (30-12-2026, `referencias/05-pintados.jpg` y `06-pintados.jpg`): las mismas ocho combinaciones del Bala, dato del usuario. Entre el cuerpo y la tapa se ve el anillo metálico de la válvula.

## Estado
- Fase 1 (forma base): aprobada con 112 mm de alto, `blender/envase_v01.blend`. Renders en `renders/fase1/`. Al ser redondo, el lado y la parte de atrás son iguales al frente.
- `referencias/900/` tiene copias del frente y de arriba a 900 x 1600, la escala en que se leyeron los puntos. Las originales no cambian.
- Fase 2 (prueba de vidrio en AR): aprobada con 112 mm de alto, `blender/envase_v02.blend`. Misma técnica de vidrio aprobada en el Bala. 8.376 triángulos, GLB de 0,86 MB y USDZ de 1,04 MB. El piso de vidrio mide 12 mm, unos 2,5 más que el del Bala, y el hueco da 30,3 ml. Hoja en `renders/fase2/hoja_comparacion.png`.
- Fase 3 (detalle): aprobada, `blender/envase_v03.blend`. Válvula con su anillo a la vista, tubo curvo, piso con el centro levantado y hoyo de unas 40 estrías en la base, contadas por frecuencia en `03-base.jpg`. La curva de abajo del hueco se amplió a 4,3 mm (la muestra de la fase 2 usaba 2,6) y la capacidad da 30,7 ml. El vidrio detallado tiene 32.768 triángulos: es la versión para hornear en la fase 5. Renders en `renders/fase3/`.
- Fase 4 (colores): aprobada, `blender/envase_v04.blend`. Seis tapas en `materiales.json`, con los mismos valores aprobados en el Bala; el tono se comprobó en `04-colores.webp`. Vidrio transparente en todas. Renders en `renders/fase4/`.
- Fase 5 (optimización): aprobada por el usuario, `blender/envase_v05.blend` y `export/aprobado_v05/`. Un GLB y un USDZ por color en `export/muestra/`: 15.592 triángulos, 1,42 MB y 1,59 MB. El anillo de la válvula va unido a la pieza `valvula`. El dibujo de la base se ajusta con `ABANICO` en `scripts/silueta.py`: 40 rayos rectos y el piso casi parejo, porque el dibujo original repetía arcos que el envase no tiene. Renders en `renders/fase5/`. Las muestras de la fase 2 se retiraron.
- Ampliación de la fase 4 (ocho colores pintados): aprobada el 30-12-2026, `blender/envase_v06.blend`. Mismos valores aprobados en el Bala. Renders en `renders/fase4_pintados/`. Llevan una pieza `cuerpo` sin interior, con el canto de la base más redondo (`base_radio_pintado`, 3,2 mm), y el `anillo`.
- Ampliación de la fase 5 (archivos ligeros de los pintados): aprobada por el usuario el 30-12-2026, `blender/envase_v07.blend` y `export/aprobado_v07/` (los 14 colores; los seis transparentes son idénticos a los de `aprobado_v05`). Vidrio opaco, tapa y anillo, sin texturas: 9.144 triángulos, GLB de 0,18 MB y USDZ de 0,22 MB por color. Hoja en `renders/fase5/pintados_visor.jpg`.

## Por decidir
- [x] Nombres de los 14 colores: aceptados por el usuario el 30-12-2026. Los seis transparentes se llaman "Transparente, tapa …" para no confundirlos con los pintados.
- [ ] Cara de abajo de los pintados: no se ve en las fotos; hoy es lisa.
- [x] Tamaño: 112 mm, aprobado por el usuario en la fase 2 (30-12-2026). El Bala sí se subió, de 114 a 120.
- [x] Diámetro del vidrio: el usuario aceptó el 30-12-2026 los 31,5 mm estimados con las fotos, sin medirlos con calibrador. La web los redondea a 3,2 cm.
- [x] Nombre para la web y el QR: "Cartier", decidido por el usuario el 30-12-2026 tras avisarle que es una marca registrada.

## Regenerar la fase 1
```
blender -b --factory-startup --python envases/comun/redondo_02_camaras.py -- --envase envase-06 --escribir
blender -b --factory-startup --python envases/comun/redondo_01_forma.py -- --envase envase-06
blender -b envases/envase-06/blender/envase_trabajo.blend --python envases/comun/03_comparar.py -- --envase envase-06 --carpeta fase1
```

## Fase 2: crear y probar la muestra
```
blender -b --factory-startup --python envases/comun/redondo_10_muestra.py -- --envase envase-06
blender -b --factory-startup --python envases/comun/redondo_12_comparar.py -- --envase envase-06 --archivo cartier_muestra --carpeta fase2
node envases/comun/servir_muestra.mjs envase-06 --wifi --puerto 4330
```

## Regenerar la fase 3
```
blender -b --factory-startup --python envases/comun/redondo_20_detalle.py -- --envase envase-06
blender -b envases/envase-06/blender/envase_trabajo.blend --python envases/comun/redondo_21_render.py -- --envase envase-06
```

## Regenerar la fase 4
```
blender -b envases/envase-06/blender/envase_v03.blend --python envases/comun/redondo_30_colores.py -- --envase envase-06
```
Deja los seis materiales en `envase_trabajo.blend`. Con `--vistas fila,dorado` saca solo esas vistas.

Los pintados: la misma orden con `--vistas guardar,fila_pintados,foto_seis,foto_dos,celeste` (o cualquier otro color).

## Regenerar la fase 5
```
blender -b --factory-startup --python envases/comun/redondo_41_exportar.py -- --envase envase-06
node envases/comun/optimizar.mjs envase-06 cartier
blender -b --factory-startup --python envases/comun/redondo_43_revisar_usdz.py -- --envase envase-06
node envases/comun/servir_muestra.mjs envase-06 --wifi --puerto 4330
```

Solo los pintados: `--colores rosa-viejo,azul-marino,negro-satinado,celeste,naranja,cafe,turquesa,rosado` en los dos scripts de Blender (con `--hoja iphone_pintados.png` en el segundo) y la misma lista como tercer dato de `optimizar.mjs`.

## Fase 6: web y QR
Hecha en el equipo del usuario el 30-12-2026 con los 14 colores, aprobada y publicada ese mismo día en www.timaran.co/360/ar/cartier-30/. Falta probar el QR y la AR en un celular real. Capturas en `renders/fase6/`. Referencia en la dirección y en el QR: `cartier-30`. No imprimir el QR hasta probarlo en un celular.

Desde la raíz: `node envases/comun/preparar_web.mjs envase-06 aprobado_v07 cartier`. Luego, desde `web/`: `npm run miniaturas`, `npm run derivados`, `npm run puntos`, `npm run qr -- https://www.timaran.co/360/` y `npm run build`. La ficha lleva `textura_intacta`, como Cintura, para que el vidrio liso no salga moteado en iPhone. Con más de 6 colores, el panel de AR de iPhone usa dos filas de botones (`GRANDE` en `web/herramientas/panel-ar.mjs`).
