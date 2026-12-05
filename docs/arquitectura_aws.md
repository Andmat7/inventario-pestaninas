# Arquitectura AWS — Inventario por conjuntos

Plan para pasar de los mockups locales (`localStorage`, WhatsApp, fotos en memoria) a AWS.
Orden: **login con PIN → subida de fotos → conteo**. La revisión del conteo por el administrador queda para después.

La cascada de tests, sus dependencias y todos los JSON están en [`tests/README.md`](../tests/README.md).

---

## 0. Decisiones tomadas

| Tema | Decisión |
|---|---|
| Login | **PIN de 4 dígitos por tienda que dura un día**. El administrador corre un script en su computador una vez al día, que crea los 5 PINs y arma el texto para enviarlos. |
| Conjuntos | Los productos se agrupan en **conjuntos** (hoy solo `pestaninas`). Por ahora **todas las tiendas** suben y editan fotos, y **todas cuentan lo mismo**. |
| Tiendas | Danubio, Soacha Parque, Soacha Centro, Terreros y San Mateo (5 tiendas distintas). |
| Pantalla de entrada | Mockup en `entrar.html`: lista de tiendas → teclado de PIN en pantalla → bienvenida. |
| Base de datos | DynamoDB. |
| Sin internet | El conteo se guarda primero en `localStorage` y se sincroniza al volver la señal. |
| Dominio | URL de CloudFront (`dxxxxxxxx.cloudfront.net`), una por ambiente. |
| Cuenta AWS | La actual, `965841988421` (`us-east-1`), con los ambientes separados por nombre. |
| WhatsApp | Se mantiene como respaldo del conteo. |
| Stock esperado | `0` en todos los productos por ahora. |
| Id de producto | **Id interno `DF0001`…** El código de barras es un dato del producto: puede faltar o repetirse. |
| Fotos | Se guarda la **foto original, igual en todos los ambientes**: sin comprimir, sin miniaturas y sin borrado automático. |
| Tests | **Todos locales**, sin Docker y sin tocar AWS. Solo se despliega con la cascada en verde. |

---

## 1. Mapa de ambientes

Se empieza con **Desarrollo** y **Producción**. **Staging** (también llamado *pruebas* o *preproducción*) se agrega cuando haya una tienda piloto; el plan ya lo deja preparado.

```mermaid
flowchart LR
  local["💻 Local<br/>tu computador<br/>moto (DynamoDB + S3 falsos)"]
  dev["🛠️ Desarrollo<br/>(dev) en AWS"]
  prod["🏬 Producción<br/>(prod) en AWS"]
  local -- "cascada completa en verde<br/>sam deploy --config-env dev" --> dev
  dev -- "probado a mano en el celular<br/>sam deploy --config-env prod" --> prod
```

| | Local | Desarrollo | Producción |
|---|---|---|---|
| Para qué | Programar y correr **todos** los tests | Probar en un celular real | Uso diario de las tiendas |
| Datos | Seed de prueba (PINs falsos) | Seed de prueba | Reales |
| Base de datos | moto en `localhost:5000` | `difer-dev-*` | `difer-prod-*` |
| Fotos | moto en `localhost:5000` | `difer-dev-photos-965841988421` | `difer-prod-photos-965841988421` |
| URL | `http://localhost:8000` | `https://d….cloudfront.net` | `https://d….cloudfront.net` |

Es **el mismo código** con un parámetro `Stage` (`dev`, `prod`). Los ambientes no comparten tablas, buckets ni PINs.

---

## 2. Arquitectura completa (simple)

```mermaid
flowchart TB
  subgraph phone["📱 Celular de la tienda"]
    ui["Web app (HTML + JS)<br/>token + conteo en localStorage"]
  end

  subgraph aws["☁️ AWS — una copia por ambiente"]
    cf["CloudFront<br/>HTTPS + caché"]
    web["S3 web<br/>archivos estáticos"]
    photos["S3 fotos<br/>originales"]
    api["API Gateway (HTTP API)"]
    fn["Lambda (Python)<br/>sessions · products · photos · counts"]
    db[("DynamoDB<br/>stores · store_pins · product_sets<br/>products · barcodes · photos · counts")]
    secret["SSM Parameter Store<br/>secreto que firma el token"]
  end

  ui --> cf --> web
  cf -- "/photos/*" --> photos
  ui -- "/api/* JSON + token" --> cf --> api --> fn --> db
  fn --> secret
  fn -- "formulario firmado" --> ui
  ui -- "sube la foto directo" --> photos
```

| Pieza | Por qué esta |
|---|---|
| **S3 + CloudFront** | El frontend ya es estático. Una sola URL sirve la web, la API (`/api`) y las fotos (`/photos`), así no hay problemas de CORS. |
| **API Gateway + Lambda** | Solo se paga cuando alguien la usa. Con 5 tiendas es casi gratis. |
| **Login propio con PIN** | Cognito exige contraseñas de 6 caracteres o más y correo o teléfono; un PIN temporal de 4 dígitos no encaja. La Lambda compara el hash del PIN y entrega un token firmado que dura hasta la medianoche, igual que el PIN. |
| **DynamoDB** | Sin servidor, con capa gratuita y sin mantenimiento. |
| **S3 con formulario firmado** | El celular sube la foto **directo a S3**. La firma limita el tipo (`image/*`), el tamaño (15 MB) y la ruta. |
| **AWS SAM** | Un `template.yaml` describe todo: `sam deploy --config-env dev`. |

Para no adivinar un PIN de 4 dígitos (10 000 combinaciones): **5 intentos fallidos bloquean la tienda 15 minutos**, y el PIN vence a la medianoche (hora de Colombia).

---

## 3. Modelos de datos (un archivo por forma)

| Modelo | Campos | Tabla DynamoDB (llave) |
|---|---|---|
| `store` | `id` (`danubio`), `name` | `stores` (`id`) |
| `store_pin` | `store_id`, `pin_hash`, `expires_at`, `failed_attempts`, `locked_until` | `store_pins` (`store_id`) |
| `product_set` | `id` (`pestaninas`), `name` | `product_sets` (`id`) |
| `product` | `id` (`DF0001`), `set_id` (→ `product_set.id`), `barcodes` (lista, puede estar vacía), `legacy_code`, `name`, `brand` | `products` (`id`), índice por `set_id` |
| `photo` | `product_id` (→ `product.id`), `kind` (`wrapped` \| `unwrapped` \| `open` \| `barcode`), `key`, `uploaded_at`, `uploaded_by` (→ `store.id`) | `photos` (`product_id` + `kind`) |
| `photo_skip` | `product_id`, `kind`, `reason` (`not_needed` \| `not_found`), `marked_at`, `marked_by` (→ `store.id`) | `photos`: misma casilla que la foto, una reemplaza a la otra |
| `count` *(fase conteo)* | `store_id`, `set_id`, `date`, `product_id`, `labeled`, `unlabeled`, `sent_at` | `counts` (`store_id#set_id#date` + `product_id`) |

La tabla `barcodes` (`barcode` + `product_id`) es solo un índice para buscar al escanear y no guarda datos nuevos.

- **Id interno**: `DF` + 4 dígitos. Ningún código de barras ni código viejo empieza por `DF`, así que no se confunden. Los productos sin código de barras (`P303`, `P460`, `P477`) imprimen su etiqueta con el id interno (Code 128).
- **Código de barras**: se guarda como texto y sin ceros a la izquierda (`00200117467` se guarda como `200117467`). Si dos productos comparten código, al escanear la app pregunta cuál es.
- **`legacy_code`** (`P1532`): sirve solo para buscar a mano o cruzar reportes viejos. Nunca se usa como llave.
- **Clave de la foto**: `DF0002/wrapped/20261128T101500Z-3f9a.jpg`. La hora y el sufijo hacen que cada cambio sea un archivo nuevo: CloudFront nunca muestra la foto vieja en caché y dos tiendas que cambian la misma foto en el mismo segundo no se pisan.

---

## 4. Flujo del módulo de fotos (depende del login)

```mermaid
sequenceDiagram
  participant T as 📱 Tienda
  participant A as API (Lambda)
  participant S as S3 fotos
  participant D as DynamoDB
  T->>A: POST /api/sessions {store_id, pin}
  A->>D: lee store_pin, compara hash
  A-->>T: {token, store, photo_set_ids}
  T->>A: GET /api/product-sets/pestaninas (token)
  A-->>T: productos + fotos existentes
  T->>A: POST /api/photos/upload-form {product_id, kind, content_type, size_bytes}
  A->>A: ¿sesión vigente? ¿el producto existe?
  A-->>T: {photo_key, upload: {url, fields}}
  T->>S: POST foto (formulario firmado)
  T->>A: POST /api/photos {photo_key}
  A->>S: ¿existe? ¿tamaño y tipo correctos?
  A->>D: guarda photo (reemplaza la anterior del mismo kind)
  A-->>T: {product_id, kind, url, uploaded_at, uploaded_by}
```

La confirmación (`POST /api/photos`) la hace el celular, no un evento de S3. Así el flujo completo se puede probar localmente.

---

## 5. Estructura de carpetas propuesta

```
inventario-pestaninas/
├── web/                       # frontend (v6 + fotos + login)
├── api/
│   ├── handlers/              # sessions.py, products.py, photos.py, counts.py
│   ├── models/                # store.py, store_pin.py, product_set.py, product.py, photo.py, count.py
│   ├── security/              # pin.py, token.py
│   └── storage/               # dynamo_tables.py, photo_bucket.py
├── scripts/                   # local_server.py, seed.py, daily_pins.py, run_cascade.py
├── tests/                     # ver tests/README.md
├── infra/template.yaml        # AWS SAM, parámetro Stage
├── requirements.txt           # dependencias fijadas
└── README.md                  # instalación (.venv) primero
```

---

## 6. Fases

1. ✅ **Entorno local**: `.venv`, moto, seed, servidor local y `run_cascade.py`.
2. ✅ **Login con PIN**: `entrar.html` conectado a la API; `entrar_mockup.html` queda como mockup sin servidor.
3. ✅ **Fotos**: `subir_fotos.html` sube cada foto al elegirla (formulario firmado → S3 → confirmar).
4. ✅ **Conteo**: `inventario_pestaninas_v6.html` guarda en el celular y sincroniza con la API; WhatsApp sigue como respaldo; stock esperado en 0.
5. ⬜ **Primer despliegue a `dev`** y prueba en un celular real.
6. ⬜ **Producción**.
7. *(Después)* Revisión del conteo por el administrador, otros conjuntos y staging.

---

## 7. Sugerencias aceptadas

- Empezar con `dev` y `prod`; staging después.
- **Alerta de costo**: ya existe `Alerta-1-USD`. Propongo agregar una de **10 USD** antes del primer despliegue (no la he creado).
- **Un JSON Schema por respuesta** en `tests/backend/api/schemas/`: sirve de test y de documentación.

## 8. Antes del primer despliegue

Estado revisado el 2026-11-29:

| Requisito | Estado |
|---|---|
| Cuenta AWS `965841988421`, usuario `aws-cli-andres` con `AdministratorAccess` | ✅ listo |
| Región `us-east-1` configurada | ✅ listo |
| Python 3.12 (el mismo runtime de Lambda `python3.12`) | ✅ instalado |
| AWS SAM CLI 1.174.1 | ✅ instalado; `sam validate --lint` aprueba `infra/template.yaml` |
| Alerta de costo `Alerta-10-USD` (correo al 80 % real y al 100 % pronosticado) | ✅ creada |
| Cascada local en verde (niveles 1–8) | ✅ ver `tests/README.md` |

Decisión por defecto: si dos tiendas cambian la misma foto casi al mismo tiempo, **queda la última** (lo prueba F-04).

Para desplegar `dev`: `python scripts/deploy.py --stage dev` y luego `python scripts/daily_pins.py --stage dev`.
