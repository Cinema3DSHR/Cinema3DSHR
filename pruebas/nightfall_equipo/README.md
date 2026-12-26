# NIGHTFALL LAB · horneado del equipo (chalecos, cinturones, cascos, pistolas, bolsas recolectoras)

Pedido del dueño (25/12/2026): texturas reales, horneado y versión liviana del equipo nuevo del operador.

- `geo/<pieza>.blend` (Git LFS): la pieza en alta y la de juego con su mapa ya hecho. Son modelos propios, armados por programa en Nexus (`tools/nightfall_lab/equipo/`). El operador y el fusil **no** están acá.
- `texturas/` (Git LFS): fotos de tela, goma, metal y rayas de ambientCG (CC0), pasadas a gris por `texturas.py` de Nexus.
- `hornear.py`: copia de `tools/nightfall_lab/equipo/hornear.py`. Salen `<pieza>_relieve.png`, `<pieza>_dibujo.png` y `<pieza>.npz`.
- `pedido.json`: piezas, muestras y superpuesto. Al subirlo arranca `hornear_equipo.yml`: una máquina por pieza, y todo queda en la Release que dice el pedido.
