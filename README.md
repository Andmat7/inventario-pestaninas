# Inventario DIFER

Conteo diario y fotos de productos por conjunto (hoy: pestañinas) para las tiendas Danubio, San Mateo, Soacha Centro, Soacha Parque y Terreros. Cada tienda entra con el **PIN del día**.

## Instalación (Windows)

Necesitas Python 3.12, y para desplegar AWS CLI y AWS SAM CLI.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
git submodule update --init
pip install -r requirements.txt
playwright install chromium
```

## Uso diario

| Qué | Comando |
|---|---|
| Probar todo en tu computador (sin AWS ni internet) | `python scripts/run_cascade.py` |
| Abrir la app localmente en http://127.0.0.1:8000 (PINs de prueba en la consola; usa la copia de producción si existe, `--seed` para el catálogo de prueba) | `python scripts/local_server.py` |
| Copiar los datos de producción a este computador (solo lee prod) | `python scripts/production_snapshot.py download` |
| Reemplazar los datos de dev con esa copia | `python scripts/production_snapshot.py restore --stage dev` |
| Crear los PINs de hoy y obtener el texto para WhatsApp | `python scripts/daily_pins.py --stage dev` (o `prod`) |
| Desplegar un ambiente (solo con la cascada en verde) | `python scripts/deploy.py --stage dev` |

## Carpetas

| Carpeta | Qué hay |
|---|---|
| `api/` | Lambda en Python (rutas `/api/*`), modelos, seguridad (PIN y token) y acceso a DynamoDB/S3 |
| `infra/` | Plantilla AWS SAM (`template.yaml`) y configuración por ambiente (`samconfig.toml`) |
| `data/catalog.json` | Tiendas, conjuntos y productos con su id interno (`DF0001`…) |
| `scripts/` | Servidor local, seed, PINs del día, cascada de tests y despliegue |
| `tests/` | La cascada de tests: [tests/README.md](tests/README.md) |
| `docs/` | Arquitectura: [docs/arquitectura_aws.md](docs/arquitectura_aws.md) |
| `entrar.html`, `inventario_pestaninas_v6.html`, `subir_fotos.html` | Las tres pantallas que se publican (login, conteo, fotos) |
| `difer_styles/` | Submódulo con los estilos compartidos entre proyectos (colores, botones, hojas, modo noche): [Andmat7/difer_styles](https://github.com/Andmat7/difer_styles) |
| `login/`, `v6/`, `fotos/`, `v3/` | Código y estilos propios de esas pantallas (`v3/` aporta la pantalla de inicio y el conteo compartido) |
| `index.html`, `entrar_mockup.html`, `inventario_pestaninas_v3.html`, `archivo/` | Mockups y versiones anteriores; no se publican |
