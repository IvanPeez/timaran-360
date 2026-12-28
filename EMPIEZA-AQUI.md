# Empieza aquí

1. **Mide el envase** con calibrador y corrige `medidas.json`.
2. **Revisa la versión de Blender.** Debe ser 5.1 o superior; si no, actualízala desde blender.org.
3. **Instala el complemento en Blender.** Entra a blender.org/lab/mcp-server y arrastra el enlace de instalación a la ventana de Blender. Hazlo dos veces: la primera agrega el repositorio y la segunda instala el complemento.
4. **Comprueba el servidor.** En Edit > Preferences > Add-ons > MCP debe decir "Server is running".
5. **Agrega el conector Blender** en la app de Claude para escritorio, desde la sección de conectores.
6. **Abre esta carpeta en Claude Code**, con Blender abierto, y pega esto:

```
Lee CLAUDE.md y BRIEF.md. Estamos en la fase 0.
Comprueba si tienes conectado el servidor MCP de Blender. Si no, busca en
este equipo con Windows el ejecutable blender-mcp que instaló el conector
de la app de Claude, muéstrame el comando "claude mcp add" exacto y espera
mi aprobación antes de ejecutarlo.
Con la conexión lista, lee la escena, confirma la versión de Blender, revisa
medidas.json y dime qué falta para empezar la fase 1. No modeles todavía.
```

**Seguridad:** el conector ejecuta en Blender código escrito por la IA, sin protección contra borrados. Guarda y cierra tus otros proyectos de Blender antes de usarlo y ten copia de tus archivos importantes.
