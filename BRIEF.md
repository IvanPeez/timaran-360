# Brief: envase en realidad aumentada

## Objetivo
El cliente escanea un QR, ve el envase en 3D en su celular y lo coloca sobre su mesa a tamaño real, sin instalar una app.

## El envase, según las fotos
Conteos y proporciones leídos de las fotos. Verificar contra ellas o contra el envase físico.

**Vidrio**
- Planta rectangular con esquinas muy redondeadas y caras ligeramente curvas. Hombros redondeados hacia un cuello corto.
- Cubierto de puntas piramidales de base cuadrada, de unos 7,4 mm por lado.
- Cara trasera: 9 filas de pirámides. Encima, una fila de facetas alargadas en el hombro y una fila de puntas pequeñas cerca del cuello.
- Unas 8 columnas en la cara trasera y 3 en cada lateral, más las de las esquinas.
- Cara frontal: panel liso y hundido que ocupa la altura de 3 filas. Quedan 2 filas de pirámides encima y 4 debajo.
- Base de vidrio grueso, con el fondo interior visible.
- Color: azul violáceo intenso arriba, que se degrada hasta transparente en el tercio inferior.

**Tapa**
- Cilindro negro brillante con hoyuelos circulares cóncavos: 6 filas, con unas 19 o 20 columnas alrededor.
- Cara superior: 21 hoyuelos (1 en el centro, anillo de 7 y anillo de 13).

**Interior**
- Válvula y tubo flexible translúcido, ligeramente inclinado. En las fotos el envase está vacío.

## Fases
| Fase | Trabajo | Entregable | Se aprueba si |
|---|---|---|---|
| 0. Preparación | Medir, conectar Blender, comprobar carpetas | `medidas.json` confirmado | El conector lee la escena |
| 1. Forma base | Silueta, hombros, panel y tapa, sin puntas | Renders grises: frente, lado, atrás, arriba | Coincide con las fotos |
| 2. Prueba de vidrio en AR | Muestra simple con unas filas de puntas, en dos variantes | GLB y USDZ de prueba en una página HTTPS | El vidrio convence en un iPhone y un Android |
| 3. Detalle | Puntas, hoyuelos, base gruesa, válvula y tubo | `.blend` detallado y renders | Los conteos y las uniones son correctos |
| 4. Materiales | Degradado, negro brillante, líquido y logo si aplican | Renders de catálogo | Color fiel al envase real |
| 5. Optimización | Versión liviana y brillos en textura | GLB y USDZ finales | Cumple las metas de `CLAUDE.md` |
| 6. Web y QR | Visor, botón de AR, publicación y QR | Enlace y QR | Funciona con un cliente real |

Plan B para la fase 2: si el vidrio no convence en iPhone, reducir las capas transparentes superpuestas, subir la opacidad y pintar los reflejos en la textura.

## Por decidir
- [x] ¿Vacío o con líquido? Vacío (aprobado en la fase 4).
- [x] ¿Logo o etiqueta en el panel frontal? Ninguno.
- [x] Colores de la página: azul, negro, rosa, cristal con tapa dorada, cristal con tapa plateada y humo (aprobados, v05).
- [ ] ¿En qué dominio se publica? Propuesta: 360.timaran.co (ver `PROJECT_BRIEF.md`).
- [ ] ¿Qué iPhone y qué Android hay para probar?
