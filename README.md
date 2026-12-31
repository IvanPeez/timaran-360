# Timarán 360°

Envases de Distribuciones Timarán en 3D y realidad aumentada.

- `BRIEF.md`: modelo 3D. `PROJECT_BRIEF.md`: aplicación web. `CLAUDE.md`: reglas de trabajo.

## Estado (31 de diciembre de 2026)
- Modelo 3D de Vale: fases 1 a 5 aprobadas. Última versión: `blender/envase_v05.blend`, con seis colores.
- Página de prueba con colores, medidas y botón de AR: aprobada. Copia intacta en `export/aprobado_v05/`.
- Aplicación web: fases W1 a W4 aprobadas. W5: el AR con panel quedó aprobado en iPhone y el modo cámara se retiró de la vista. W6 (revisión) hecha. W7 (publicación): la app está publicada desde el 29-12-2026; faltan las pruebas de la lista "Pendiente".
- Probar en el celular: `npm run celular` (compila y sirve esa versión; hay que repetirlo tras cada cambio) y abrir `https://<IP del equipo>:4322` desde la misma wifi. Hay que aceptar la advertencia del certificado. Mientras corre, cualquiera en esa red puede ver la página.
- Modo cámara (retirado de la vista, se abre con `?camara=1`): el navegador solo abre la cámara en `localhost` o con HTTPS. En computador el botón aparece únicamente con `npm run dev`. Para quitarlo: `web/src/scripts/camara.ts`, el botón, el video y los estilos marcados "Modo camara" en `Visor.astro`.
- El primer envase es Vale, de 100 ml. Sus archivos usan el identificador `envase-01`; en la dirección y en el QR aparece como `vale-100`.
- Segundo envase: Rassas, de 110 ml, con cuatro colores. Su identificador es `envase-02`. Sus archivos viven en `envases/envase-02/` y su estado en `envases/envase-02/BRIEF.md`. Sus seis fases están aprobadas y está en la web local y en la página de prueba desde el 29-12-2026. Capacidad confirmada por el usuario: 110 ml. La portada abre con Vale (el de menor `orden`).
- Tercer envase: Corrugado, de 60 ml, solo cristal transparente, sin tapa ni válvula. Su identificador es `envase-03` y su estado está en `envases/envase-03/BRIEF.md`. Sus seis fases están aprobadas y está en la web local y en la página de prueba desde el 29-12-2026.
- Cuarto envase: Cintura, de 30 ml, solo cristal transparente, sin tapa ni válvula. Su identificador es `envase-04` y su estado está en `envases/envase-04/BRIEF.md`. Sus seis fases están aprobadas y está en la web local y en la página de prueba desde el 29-12-2026.
- Quinto envase: Bala, de 30 ml, con 14 colores: seis transparentes y ocho pintados. Su identificador es `envase-05` y su estado está en `envases/envase-05/BRIEF.md`. Sus seis fases están aprobadas y está publicado desde el 30-12-2026.
- Sexto envase: Cartier, de 30 ml, con los mismos 14 colores. Su identificador es `envase-06` y su estado está en `envases/envase-06/BRIEF.md`. Sus seis fases están aprobadas y está publicado desde el 30-12-2026.
- Séptimo envase: Vale, de 50 ml, con siete colores: los seis del Vale de 100 ml y cristal con tapa rose gold. Su identificador es `envase-07`, su referencia `vale-50` y su estado está en `envases/envase-07/BRIEF.md`. Sus seis fases están aprobadas y está publicado desde el 31-12-2026.
- Octavo envase: Ibiza, de 250 ml, con cuatro colores y tapa que se quita con un botón. Su identificador es `envase-08`, su referencia `ibiza-250` y su estado está en `envases/envase-08/BRIEF.md`. Sus seis fases están aprobadas y está publicado desde el 31-12-2026.
- La app está en www.timaran.co/360/ y solo se llega con los QR. Tiene a Vale, Rassas, Corrugado, Cintura, Bala, Cartier, Vale de 50 ml e Ibiza.

### Pendiente
- Confirmar en un Samsung S22 que en realidad aumentada el envase aparece rápido y queda apoyado en la mesa.
- Probar en un celular real el QR y la realidad aumentada de Corrugado y Cintura, y en iPhone los colores nuevos de Vale.
- Probar en un iPhone y en un Android el QR y la realidad aumentada de Bala y Cartier, sobre todo el panel de iPhone con dos filas de colores.
- Confirmar el nombre comercial de Corrugado y Cintura antes de imprimir: va en la dirección del QR.
- Medir el ancho y el fondo de la base de Corrugado y Cintura; hoy están estimados con fotos.
- Probar en un iPhone y en un Android el QR y la realidad aumentada del Vale de 50 ml: tamaño, que quede fijo y el rosa en iPhone, que sale más intenso.
- Ibiza: confirmar los nombres de los colores y el ancho del cuerpo, y probar en un iPhone y en un Android el QR, el AR y el botón de la tapa.

## Continuar en otro equipo
1. Instala Git, Node.js 22 o superior, Python 3 y Claude Code. Blender 5.1 o superior solo hace falta para cambiar el modelo.
2. Descarga el proyecto: `gh repo clone IvanPeez/timaran-360`
3. Abre la carpeta en Claude Code y escribe: "Lee README.md, CLAUDE.md y PROJECT_BRIEF.md y dime en qué vamos."

Ver la aplicación: `cd web`, la primera vez `npm install`, luego `npm run dev`, y abrir http://localhost:4321

## Sumar un envase
1. Modelos en `web/public/modelos/<id>/<color>.glb` y `.usdz`.
2. Datos en `web/src/content/envases/<id>.json`: nombre, orden, medidas y colores. Sirve de ejemplo `envase-01.json`.
3. Desde `web/`: `npm run miniaturas`. Crea la imagen de cada color con el Chrome o Edge instalado.
4. `npm run build`. Si falta algún archivo, se detiene y dice cuál.

No hay que tocar código. El enlace queda en `/envase/<id>?color=<color>`.

`scripts/42_preparar_web.py` es solo para Vale. Para los envases de `envases/`, desde la raíz: `node envases/comun/preparar_web.mjs envase-02 aprobado_v05 rassas` hace los pasos 1 y 2. Luego, desde `web/`: `npm run miniaturas` y `npm run derivados`. Se editan a mano el nombre del envase, el orden y las muestras de color.

Antes de empezar a trabajar: `git pull`. Al terminar: guardar los cambios con un commit y `git push`. Los archivos `.blend` no se pueden combinar, así que conviene no editarlos en los dos equipos a la vez.

## Regenerar los modelos
Con `blender` apuntando al ejecutable, desde la raíz del proyecto:

```
blender -b --factory-startup --python scripts/20_detalle.py
blender -b blender/envase_trabajo.blend --python scripts/30_materiales.py
blender -b blender/envase_trabajo.blend --python scripts/40_hornear.py -- azul      (y rosa, cristal, humo)
blender -b --factory-startup --python scripts/41_exportar.py
python scripts/42_preparar_web.py
```

El paso 40 crea unos 280 MB en `export/final/`, que no se suben al repositorio. Los colores y materiales están en `scripts/materiales.json` y las medidas en `medidas.json`.

## Página de prueba en internet

https://ivanpeez.github.io/timaran-360/ (GitHub Pages, rama `gh-pages`).

Para actualizarla, desde `web/`: `npm run paginas -- --publicar`. Sube solo la versión compilada; el código se guarda aparte, con un commit en `main`. No es la dirección definitiva: no imprimir el QR con ella.

## Trabajar en la app

En un equipo nuevo, con Git, Node 24 y Chrome (o Edge) instalados y acceso a este repositorio en GitHub:

```
git clone https://github.com/IvanPeez/timaran-360.git
cd timaran-360/web
npm ci
npm run derivados
```

Para cada cambio, desde `web/`: `git pull` antes de empezar, `npm run dev` para verlo en `http://localhost:4321`, commit y push a `main` para guardarlo, y `npm run publicar` para que salga en timaran.co. El push a `main` guarda, pero no publica.

## Dirección definitiva

`www.timaran.co/360/`, publicada el 29-12-2026. `npm run definitiva` (en `web/`) la compila en `web/dist-definitiva/`; `npm run publicar` además la sube a la rama `vercel`, y el proyecto `timaran-360` de Vercel la publica solo. Las demás ramas no se publican en Vercel (`vercel.json`). La web de timaran.co (repositorio `TimaranWeb`) pasa `/360/` a ese proyecto con dos reglas en su `vercel.json`. No quitarlas: los QR impresos dependen de ellas.

## AR de iPhone con panel

`npm run panel-ar` crea `web/public/modelos/<id>/panel/<color>.usdz`: todos los colores (14 como máximo), un panel que se toca y las medidas, en un solo archivo. Lo abre el botón "Ver en mi espacio". Hay que repetirlo si cambian los modelos, los colores o las medidas.

## Cargador

Mientras llega el modelo, una esfera de puntos toma la forma del envase. Los puntos salen del `.glb` con `npm run puntos` (en `web/`) y se guardan en `web/src/datos/puntos.json`. Hay que repetirlo al agregar un envase o cambiar su forma.

## Archivos derivados

`npm run derivados` (en `web/`) crea los modelos ligeros de la página (`ligero/`) y el AR de iPhone con panel (`panel/`). No se guardan en el repositorio: hay que ejecutarlo en una copia nueva y cada vez que cambien los modelos, los colores o las medidas.

## QR del catálogo

- `npm run qr` (en `web/`): un QR por referencia hacia la página de prueba y `hoja-de-prueba.pdf`, en `export/qr/`.
- `npm run qr -- https://www.timaran.co/360/`: los de imprenta. Ya están en `export/qr/www.timaran.co_360/` y la dirección funciona. No imprimir hasta probarlos en un celular.
- La referencia de cada envase es el campo `enlace` de su archivo en `web/src/content/envases/` (`vale-100`: nombre y capacidad). No se cambia después de imprimir.
- Nada enlaza a la app y los buscadores no la muestran. En la dirección definitiva, entrar sin referencia lleva a timaran.co (`web/herramientas/definitiva.mjs`).
- En el catálogo PDF, enlazar la foto del envase a la misma dirección del QR: en el celular se toca, no se escanea.
