# Timarán 360° — Brief del proyecto

Lo marcado `[supuesto]` lo decidí yo y se puede cambiar. Lo marcado `[por confirmar]` necesita un dato de Timarán.
El modelo 3D tiene su propio brief en `BRIEF.md`. Esta aplicación corresponde a su fase 6.

## 1. Resumen
- **Qué es:** visor web de los envases de Distribuciones Timarán en 3D y realidad aumentada, a tamaño real. Empieza con un envase y crece con los demás.
- **Público:** `[supuesto]` marcas y emprendedores de perfumería que eligen envase, casi siempre desde el celular y a través de un QR en vitrina, empaque o catálogo.
- **Acción principal:** `[supuesto]` cotizar por WhatsApp con el envase y el color ya escritos en el mensaje.
- **Acción secundaria:** ver el envase en su mesa (AR).

## 2. Alcance
**Primera versión**
- Visor 3D con giro, seis colores y medidas en pantalla.
- AR a tamaño real: GLB en Android, USDZ en iPhone.
- Selector de envases, preparado para sumar modelos.
- Cotizar por WhatsApp, enlaces a Instagram, al catálogo y a timaran.co.
- Enlace propio por envase y color, para que cada QR abra justo el que corresponde.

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
| GSAP + ScrollTrigger | Entrada, paneles y cambio de color | Control fino de secuencias |
| CSS con variables | Estilos | Reutiliza los tokens que ya usa timaran.co |
| JSON por envase | Catálogo | Sumar un envase es añadir un archivo y sus modelos |

Lenis no se incluye: la pantalla principal es una app sin scroll largo, y el gesto de arrastrar ya gira el envase.

**Dirección:** `[supuesto]` subdominio `360.timaran.co`, sin tocar la web actual. Alojamiento por decidir; nada se publica sin aprobación.

## 4. Lineamientos visuales
**Idea central:** el envase es lo único sólido de la pantalla. Todo lo demás son paneles de vidrio que flotan a su alrededor, a distintas profundidades, como en unas gafas de realidad aumentada.

### Paleta (base tomada de timaran.co)
| Token | Valor | Uso |
|---|---|---|
| `--color-bg` | `#0a0a0a` | Fondo general y carga |
| `--color-bg-2` | `#141414` | Superficies sólidas |
| `--color-fg` | `#f2f0eb` | Texto |
| `--color-muted` | `#8c8a85` | Texto secundario, solo sobre fondo sólido |
| `--color-accent` | `#c9a961` | Solo acción principal y selección |
| `--color-accent-2` | `#e6d3a3` | Estado activo del dorado |
| `--glass` | `rgba(20,20,20,.72)` | Relleno de paneles; mantiene legible el texto incluso sobre fondo claro |
| `--glass-line` | `rgba(242,240,235,.16)` | Borde de paneles |
| `--glass-blur` | `24px` (12px en celular) | Desenfoque |
| `--scene-1`, `--scene-2` | por color de envase | Luz de la escena |

**Escena:** no puede ser negra plana. El envase negro desaparecería y el cristal perdería su transparencia. Detrás del envase hay una luz suave que cambia con cada color y cae a oscuro en los bordes.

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
| timaran.co | Logo, tipografía, paleta, curva `cubic-bezier(.22,1,.36,1)`, contacto | El grano y las siluetas del fondo |

## 6. Estructura
| Ruta | Contenido |
|---|---|
| `/` | Abre el último envase publicado `[supuesto]` |
| `/envase/[id]?color=humo` | Visor de un envase; destino de los QR |

**Escritorio**
- Arriba: logo y cápsula con "Envases", "Catálogo" y "Cotizar".
- Centro: envase con medidas ancladas en el espacio.
- Izquierda: barra vertical con Colores, Medidas y Envases.
- Derecha: panel de la herramienta activa, girado levemente hacia el centro.
- Abajo: cápsula con "Ver en mi mesa" y el selector de color.

**Celular** (diseño principal)
- El envase ocupa al menos el 55 % de la altura.
- Los paneles laterales pasan a una sola hoja de vidrio inferior; se ve una herramienta a la vez.
- "Ver en mi mesa" y "Cotizar" siempre al alcance del pulgar.

**Panel Envases:** muestra los que ya tienen 3D. Con uno solo, enlaza al catálogo de timaran.co. No se inventan productos.

**WhatsApp:** (+57) 302 1174571, con mensaje "Quiero cotizar el envase [nombre], color [color]".
**Contacto:** Instagram @distribuciones_timaran. Los enlaces de Facebook y LinkedIn de timaran.co llevan a la portada de cada red, así que no se usan hasta tener los correctos.

## 7. Animaciones
| Momento | Efecto | Duración |
|---|---|---|
| Entrada | El envase aparece girando 25° y los paneles llegan desde el fondo, uno tras otro | 900 ms, una sola vez |
| Mover el cursor o girar el envase | Los paneles se desplazan levemente según su profundidad | continuo, máximo 10 px |
| Cambio de color | La luz de la escena funde al nuevo tono mientras cambia el modelo | 500 ms |
| Medidas | Las líneas se trazan de un extremo al otro y luego aparece la cifra | 400 ms |
| Cambio de herramienta | El panel sale hacia atrás y el nuevo avanza | 300 ms |
| Pulsar | Escala .97 | 150 ms |

Solo se animan `transform` y `opacity`. Con `prefers-reduced-motion` todo pasa a fundidos cortos, sin paralaje ni giro.

## 8. Rendimiento y accesibilidad
- Texto e imagen del envase visibles antes que el 3D; LCP menor de 2,5 s en 4G.
- Se carga solo el color elegido (1,1 a 3,9 MB en Android y web; el USDZ de iPhone, hasta 5 MB, solo al abrir el AR).
- Máximo 3 paneles con desenfoque a la vez en celular.
- Contraste AA, foco visible, manejo con teclado, nombre de cada color en texto.
- Si el 3D falla, queda una imagen con las medidas y el botón de cotizar.

### Límites del AR
- **iPhone:** al abrir el AR manda la interfaz de Apple. Ahí no se pueden mostrar nuestros paneles, medidas ni colores.
- **Android:** en los equipos compatibles sí se pueden mostrar controles propios sobre la cámara; falta probarlo.
- **Modo cámara (propuesta):** la cámara del celular como fondo de la página, con el envase y los paneles encima. Da el efecto de las gafas también en iPhone, pero el envase no queda fijo en la mesa ni a escala exacta. Por eso complementa al AR, no lo reemplaza.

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
- [ ] Nombre o referencia del envase en el catálogo de Timarán. "Valentino" es una marca registrada y "100 ml" no coincide con lo calculado en el modelo (88 ml al borde, con una pared supuesta de 4 mm).
- [ ] Qué envases siguen. Por cada uno: fotos de frente, lado, atrás y arriba, más medidas.
- [ ] Destino del QR: vitrina, empaque, catálogo impreso u otro.
- [ ] Dónde se administra el dominio timaran.co.
- [ ] Un Android para probar.
