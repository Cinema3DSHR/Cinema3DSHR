# NIGHTFALL LAB · horneado de los módulos de prueba

Carpeta aparte: no toca «A la deriva», las herramientas comunes ni los otros hornos. Si se borra junto con `.github/workflows/hornear_nightfall.yml`, no cambia nada más.

| Archivo | Para qué |
|---|---|
| `recursos.py` | baja las texturas y los muebles de Poly Haven (licencia CC0) |
| `pintar.py` | dibuja carteles, pantallas y lomos de carpetas (sin marcas reales) |
| `modulos.py` | los seis módulos: oficina, archivo, pasillo, hall, fachada y puerta |
| `hornear.py` | un pase de un módulo: malla, color, una luz, luz fina o sondas |
| `ciudad.py` | la ciudad de fondo (día, atardecer, noche) |
| `armar.py` | junta los pases en lo que usa la app |
| `pedido.json` | qué se hornea; al subirlo a la rama arranca el flujo |

El resultado (`nightfall-listo`) lo usa la app `nightfall_lab/` del repositorio del juego. El operador y el fusil no están acá.
