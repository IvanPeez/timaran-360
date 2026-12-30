# Timarán 360° — Brief del proyecto

Lo marcado `[supuesto]` lo decidí yo y se puede cambiar. Lo marcado `[por confirmar]` necesita un dato de Timarán.
El modelo 3D tiene su propio brief en `BRIEF.md`. Esta aplicación corresponde a su fase 6.

## 1. Resumen
- **Qué es:** visor web de los envases de Distribuciones Timarán en 3D y realidad aumentada, a tamaño real. Empieza con un envase y crece con los demás.
- **Público:** `[supuesto]` marcas y emprendedores de perfumería que eligen envase, casi siempre desde el celular y a través de un QR en vitrina, empaque o catálogo.
- **Acción principal:** explorar el envase: girarlo, cambiar de color y verlo en su mesa (AR). Lo importante es la experiencia.
- **Acción secundaria:** cotizar por WhatsApp con el envase y el color ya escritos en el mensaje. El enlace es discreto a propósito.

## 2. Alcance
**Primera versión**
- Visor 3D con giro, seis colores y medidas en pantalla.
- AR que abre a tamaño real: GLB en Android, USDZ en iPhone. El cliente puede cambiar el tamaño y ve el porcentaje (decisión del 28-12-2026).
- Selector de envases, preparado para sumar modelos.
- Cotizar por WhatsApp, enlaces a Instagram, al catálogo y a timaran.co.
- Un QR por referencia (`/ar/vale-100/`); el color se elige dentro. Los enlaces con `?color=` siguen sirviendo.

**Más adelante** (la estructura de datos ya les deja sitio; no se muestran hasta que existan)
- Intercambio de tapas y válvulas.
- Comparación de 30, 50 y 100 ml. Requiere modelar cada tamaño con medidas reales.
- Simulación de etiquetas personalizadas.
- Ficha técnica descargable.

**Fuera de alcance por ahora:** precios (timaran.co explica que dependen del volumen), pagos, login, CMS, varios idiomas.

## 3. Stack técnico
| Tecnología | Uso | Por qué |
|---|---|---|
| Astro + TypeScript | Base del sitio | Página estática y rápida; una ruta por envase |
| `<model-viewer>` 4.4 | Visor 3D y AR | Ya probado con estos modelos; resuelve AR en iPhone y Android |
| Animaciones de CSS y del navegador | Entrada, paneles, cambio de color y de envase | Siguen fluidas mientras se procesa el 3D. GSAP está instalado pero no se usa |
| CSS con variables | Estilos | Reutiliza los tokens que ya usa timaran.co |
| JSON por envase | Catálogo | Sumar un envase es añadir un archivo y sus modelos |

Lenis no se incluye: la pantalla principal es una app sin scroll largo, y el gesto de arrastrar ya gira el envase.

**Dirección:** `www.timaran.co/360/`, como proyecto aparte en el equipo de Vercel de timaran.co. La web actual solo suma una regla que le pasa esa ruta; no hace falta Squarespace. Un subdominio propio queda para más adelante. Se llega solo por QR o enlace; nada se publica sin aprobación.

## 4. Lineamientos visuales
**Idea central:** el envase es lo único sólido de la pantalla. Todo lo demás son paneles de vidrio que flotan a su alrededor, a distintas profundidades, como en unas gafas de realidad aumentada.

### Paleta (base tomada de timaran.co)
| Token | Valor | Uso |
|---|---|---|
| `--color-bg` | `#0a0a0a` | Fondo general y carga |
| `--color-bg-2` | `#141414` | Superficies sólidas |
| `--color-fg` | `#f2f0eb` | Texto |
| `--color-muted` | `#8c8a85` | Texto secundario, solo sobre fondo sólido |
| `--color-accent` | `#7959f8` | Botón principal, selección y cargador (desde el 29-12-2026; antes dorado `#c9a961`) |
| `--color-accent-2` | `#a98bff` | Tono claro del acento |
| `--glass` | oscuro `rgba(18,18,20,.38)`, claro `rgba(255,255,255,.4)` | Relleno del vidrio líquido |
| `--glass-edge`, `--glass-edge-2` | por modo | Brillo del canto del vidrio |
| `--glass-line` | por modo | Divisiones dentro de la tarjeta |
| `--glass-blur` | `18px` (14px en celular) | Desenfoque |
| `--pared-*`, `--piso-*`, `--haz*` | por modo, neutros | Cuarto donde se apoya el envase |

**Modos claro y oscuro:** la tabla muestra los valores del modo oscuro; los del claro están en `web/src/styles/tokens.css`. La página abre en modo claro y recuerda el que se elija.

**Escena:** un cuarto con pared, piso y un haz de luz en diagonal, de borde cálido y borde frío. Es neutro y no toma el color del envase, para no alterar cómo se ve. El modo oscuro es el mismo cuarto de noche. No puede ser negro plano, porque el envase negro desaparecería y el cristal perdería su transparencia.

**Vidrio líquido:** poco tinte, canto brillante, sombra suave y refracción en el borde. La refracción solo se ve en Chrome y Edge de computador; los demás navegadores muestran el vidrio sin ella.

### Tipografía
- **Clash Grotesk**, la de timaran.co, servida desde la propia web. Pesos 200, 300, 400, 500 y 600.
- Nombre del envase: 300, `clamp(2rem, 6vw, 4.5rem)`, tracking `-.03em`.
- Cuerpo: 400, `clamp(1rem, 1.1vw, 1.125rem)`.
- Medidas y cifras: 500, `tabular-nums`.
- Las mayúsculas muy espaciadas de timaran.co se reservan para el logo y poco más: en un panel pequeño cuestan de leer.

### Espaciado y forma
- Escala de 4 px: 4, 8, 12, 16, 24, 32, 48.
- Radios: panel 28 px, controles dentro del panel 16 px, barras y botones flotantes en forma de cápsula.
- Zona táctil mínima: 48 px.
- Cortes: celular hasta 767, tableta 768–1099, escritorio desde 1100.

### Tono
- **Sí:** preciso, elegante, sereno, táctil. `[supuesto]`
- **No:** neón, estética de ciencia ficción, partículas, paneles de adorno sin función, íconos o logos de Apple.

## 5. Referencias
| Referencia | Qué se toma | Qué no |
|---|---|---|
| Imágenes de paneles tipo gafas (`referencias/web/`) | Vidrio translúcido, barra vertical de íconos separada del panel, cápsula de acciones bajo el contenido, paneles laterales girados hacia quien mira | Apps, marcas y fotos |
| kivoagentic.ai | Objeto 3D al centro con cápsulas en órbita a su alrededor, menú flotante en cápsula, titular en dos tonos, transiciones suaves de 300 a 700 ms | Naranja, fondo claro, textos |
| Video de Pinterest elegido el 28-12-2026 | Cuarto con luz diagonal, paneles lechosos, el elemento tocado crece hasta ser la vista siguiente, lo que sale se desenfoca | Contenido, marcas y fotos |
| timaran.co | Logo, tipografía, paleta, curva `cubic-bezier(.22,1,.36,1)`, contacto | El grano y las siluetas del fondo |

## 6. Estructura
| Ruta | Contenido |
|---|---|
| `/` | En la dirección definitiva lleva a timaran.co; en la página de prueba abre con Vale |
| `/ar/[referencia]/` | Entrada desde el catálogo (QR o enlace): el envase y un solo botón que abre el AR; al cerrarlo queda el visor |
| `/envase/[referencia]/?color=humo` | Visor de un envase |

**Escritorio**
- Arriba: logo y botón de modo claro u oscuro. En celular se suma el botón del modo cámara.
- Centro: envase. Las medidas vienen prendidas; un interruptor en Medidas las oculta, y la elección se mantiene al cambiar de herramienta o de color y al recargar.
- Izquierda: barra vertical con Colores, Medidas y Envases.
- Derecha: una sola tarjeta con el nombre, la herramienta activa y "Cotizar", girada levemente hacia el centro.

**Celular** (diseño principal)
- El envase ocupa al menos el 55 % de la altura.
- La tarjeta va abajo y la barra de herramientas debajo de ella; se ve una herramienta a la vez.
- "Ver en mi espacio" y "Cotizar" siempre al alcance del pulgar; "Cotizar" es un enlace pequeño.

**Panel Envases:** muestra los que ya tienen 3D, con su miniatura en el color que se está viendo si lo tienen, y un enlace al catálogo de timaran.co. No se inventan productos.

**WhatsApp:** (+57) 302 1174571, con mensaje "Quiero cotizar el envase [nombre], color [color]".
**Contacto:** Instagram @distribuciones_timaran. Los enlaces de Facebook y LinkedIn de timaran.co llevan a la portada de cada red, así que no se usan hasta tener los correctos.

## 7. Animaciones
| Momento | Efecto | Duración |
|---|---|---|
| Entrada | El envase aparece girando 25° y los paneles llegan desde el fondo, uno tras otro | 900 ms, una sola vez |
| Girar el envase | En pantalla grande se desplazan los paneles y el fondo; en celular solo la luz y el piso, porque mover el vidrio triplica el costo de cada cuadro | continuo, hasta unos 17 px |
| Mover el cursor (hecho en W2) | Los paneles se desplazan según su profundidad. A menos de 200 px se inclinan hacia el cursor y lo siguen | continuo, hasta unos 24 px y 10° |
| Cambio de modo (hecho en W2) | Fundido entre los dos escenarios | 500 ms |
| Cambio de color | El haz de luz se desplaza por la pared mientras cambia el modelo | 1,1 s la luz, 500 ms el envase |
| Cambio de envase | La miniatura crece hasta ocupar el escenario. En Firefox la página cambia sin este efecto | 600 ms |
| Medidas | Las líneas se trazan de un extremo al otro y luego aparece la cifra | 400 ms |
| Cambio de herramienta | El panel sale hacia atrás, desenfocándose, y el nuevo avanza; la marca de la barra se desliza | 300 ms |
| Acercar, alejar o cambiar el tamaño en el AR | Aparece el porcentaje sobre el envase y se va al soltar. En iPhone lo muestra la app de Apple. 100 % es el tamaño real en el AR y sobre la cámara (visto a 45 cm); en la página es la vista inicial | visible 900 ms, fundido 300 ms |
| Pulsar | Escala .97 | 150 ms |

Se animan `transform` (o `translate` y `scale`) y `opacity`; las excepciones son el trazo de las líneas de medida, que se dibuja en SVG, y un desenfoque breve en textos y paneles pequeños. Las animaciones usan CSS y las funciones del navegador, no GSAP: así siguen fluidas mientras se procesa el modelo 3D. Si un equipo no sostiene los cuadros, el vidrio deja de desenfocar. Con `prefers-reduced-motion` todo pasa a fundidos cortos, sin paralaje ni giro.

## 8. Rendimiento y accesibilidad
- Texto e imagen del envase visibles antes que el 3D; LCP menor de 2,5 s en 4G.
- Se carga solo el color elegido, en versión ligera (1 a 2,6 MB). El AR de iPhone pesa 8,9 MB y se adelanta en segundo plano: trae los seis colores.
- Medido en W6 con red de 9 Mb/s y procesador 4 veces más lento: el envase se ve en 1,4 s, el 3D en 6,1 s y nada salta de sitio (CLS 0).
- Máximo 3 paneles con desenfoque a la vez en celular.
- Contraste AA, foco visible, manejo con teclado, nombre de cada color en texto.
- Si el 3D falla, queda una imagen con las medidas y el botón de cotizar.

### Límites del AR
- **iPhone:** al abrir el AR manda la interfaz de Apple. Ahí no se pueden mostrar nuestros paneles, medidas ni colores.
- **Android:** en los equipos compatibles, el envase queda fijo en la mesa y nuestra tarjeta de colores se ve encima. Probado en un Samsung S22 el 29-12-2026: abría, pero el envase se movía al caminar. Corregido ese día en `web/src/scripts/anclar.ts` (se coloca en el punto real de la mesa y usa un ancla del sistema); en la segunda prueba quedó fijo, pero tardaba en aparecer y a veces flotaba. Se corrigió la búsqueda de la mesa y la altura se revisa todo el tiempo; falta confirmarlo en el equipo.
- **AR con panel (aprobado en iPhone el 29-12-2026):** un solo botón, "Ver en mi espacio". En iPhone, un panel 3D que se toca dentro del AR. En Android, nuestra tarjeta sobre el AR de la página y, si no abre, el AR de Google; falta probarlo en un Android compatible: el primero probado no lo es (Play Store no permite instalar Servicios de Google Play para RA). En esos equipos la página lo avisa y queda el visor 3D.
- **Modo cámara (prototipo de W5, retirado de la vista el 28-12-2026):** sobre un video el envase no puede quedar completamente fijo. El código sigue y se abre con `?camara=1`. La cámara del celular como fondo de la página, con el envase y los paneles encima. Se ofrece en iPhone y Android. Con "Fijar aquí" el envase se queda en su punto: el giroscopio mide el giro y la textura de la mesa corrige el pulso y los pasos cortos (`fijar.ts`, `rastro.ts`). Sobre una superficie lisa solo queda el giroscopio y tiembla. Siempre se ve la misma cara y no está a escala exacta. Por eso complementa al AR, no lo reemplaza, y la tarjeta avisa que no se ve a tamaño real. La imagen no se graba ni sale del equipo. La cámara se apaga al cerrar el modo, al abrir el AR, al ocultar la página y al pasar a otro envase.

## 9. Plan por fases
Cada fase termina con capturas y espera aprobación. Todo en local.

| Fase | Trabajo | Listo cuando |
|---|---|---|
| W1. Base | Proyecto Astro en `web/`, tokens, fuente, logo, datos por envase, visor actual migrado | Funciona igual que la página aprobada |
| W2. Interfaz | Paneles de vidrio, barra, cápsulas, versión celular y escritorio | Todo se usa cómodo con una mano |
| W3. Movimiento | Animaciones de la sección 7 | Fluido en un celular de gama media |
| W4. Envases | Selector, enlaces por envase y color, WhatsApp | Sumar un envase no exige tocar código |
| W5. Modo cámara | Prototipo de paneles sobre la cámara | Se decide si se queda |
| W6. Revisión | Accesibilidad, rendimiento, textos | Metas de la sección 8 |
| W7. Publicación | Subdominio HTTPS, AR en iPhone y Android, QR | Solo con aprobación expresa |

La página aprobada en v05 se conserva en `export/aprobado_v05/`.

## 10. Por confirmar
- [x] El primer envase se llama Vale y es de 100 ml (dato de Timarán, 28-12-2026). El modelo calcula 88 ml porque su pared interior de 4 mm es estimada; por fuera las medidas son las reales.
- [x] Enlace del QR: nombre y capacidad, como `vale-100`.
- [ ] Qué envases siguen. Por cada uno: fotos de frente, lado, atrás y arriba, más medidas.
- [x] Destino del QR: catálogo impreso o en pantalla, antes de comprar. En el PDF, el envase también es un enlace que se toca.
- [x] El dominio timaran.co se administra en Squarespace y la web está en Vercel.
- [ ] Un Android para probar.
