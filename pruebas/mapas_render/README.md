# Render de mapas prerenderizados (Operaci-n-Nexus-1)

Los scripts de esta carpeta son **copias** de `Operaci-n-Nexus-1/tools/mapas/` (esa es la fuente; si se cambia allá, copiar acá antes de lanzar).
Flujo: `.github/workflows/render_mapa.yml` — ver `Operaci-n-Nexus-1/docs/PRERENDER/04_RENDER_NUBE.md`.

* Fuente del mapa (GLB exportado por Godot + manifiesto + plan): Release `mapa-<id>-v<NNN>` de ESTE repositorio (nunca en el historial de Git).
* Se lanza con `workflow_dispatch` (desde la rama por defecto) **o** subiendo `pruebas/mapas_render/pedido.json` a una rama `ccr-*` (trigger `push`).
* 60 trabajos como máximo; cada trabajo = un lote de mosaicos (`repartir.py`); un mosaico pertenece a un solo lote.
