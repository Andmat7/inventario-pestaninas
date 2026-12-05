# Cascada de tests

Lista de **todos** los tests para supervisarlos: qué revisa cada uno, de qué depende y qué JSON espera.
La arquitectura está en [`docs/arquitectura_aws.md`](../docs/arquitectura_aws.md). Para recorrer las dependencias, abre [`docs/mapa_tests.html`](../docs/mapa_tests.html) en el navegador.

- **Todo corre local**: sin AWS, sin Docker, sin internet. DynamoDB y S3 se simulan con [moto](https://github.com/getmoto/moto).
- **Orden**: login → fotos → conteo. La revisión del conteo por el administrador **no** está incluida todavía.
- **Estado**: ⬜ por hacer · 🟨 escrito · ✅ pasa · ❌ falla · ⏭️ omitido (falló una dependencia)

---

## Cómo se corre

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
python scripts/run_cascade.py              # toda la cascada, se detiene en el primer nivel que falle
python scripts/run_cascade.py --level api  # solo un nivel: unit, environment, database, storage, api, ui, flows
```

`run_cascade.py` corre los niveles en orden (unos 3 minutos en total). Dentro de cada nivel, `pytest-dependency` **omite** (⏭️) un test si su dependencia falló, así el error se ve donde nació y no en cada test que viene después.

---

## Mapa de la cascada

```mermaid
flowchart TB
  L1["1 · Unitarios (U)<br/>lógica pura, sin red"]
  L2["2 · Entorno local (E)<br/>moto + seed + servidor"]
  L3["3 · Base de datos (D)<br/>consultas DynamoDB"]
  L4["4 · Fotos en S3 (S)<br/>formulario firmado"]
  L5["5 · API / JSON (A)<br/>cada endpoint y su JSON"]
  L6["6 · Pantallas (I)<br/>Playwright en celular"]
  L7["7 · Flujos (F)<br/>las 5 tiendas a la vez"]
  L8["8 · Conteo (C)<br/>celular + servidor"]
  L1 --> L2 --> L3 --> L4 --> L5 --> L6 --> L7 --> L8
  L3 --> L5
```

### Cadena crítica: el login va primero porque las fotos dependen de él

```mermaid
flowchart LR
  U07["U-07 formato PIN"] --> U08["U-08 hash PIN"] --> D03["D-03 guardar PIN"] --> A03["A-03 login OK"]
  U11["U-11 token"] --> A03
  A03 --> A09["A-09 sesión actual"] --> A14["A-14 pedir formulario foto"]
  D09["D-09 conjunto existe"] --> A14
  S02["S-02 subir a S3"] --> A17["A-17 confirmar foto"]
  A14 --> A17 --> A21["A-21 ver fotos"]
  A03 --> I03["I-03 entrar en pantalla"] --> I12["I-12 subir foto en pantalla"]
  A17 --> I12 --> F02["F-02 Danubio completa los 18 productos"] --> F03["F-03 otras tiendas las ven y editan"]
```

### Estructura de carpetas

```
tests/
├── README.md
├── conftest.py               # arranca moto + servidor local una vez por corrida (puertos 5199/8199)
├── cascade.py                # @step("A-04", "A-03"): id del test y de qué depende
├── api_client.py             # cliente HTTP para el servidor local
├── environment/              # nivel 2
├── backend/
│   ├── unit/                 # nivel 1
│   ├── database/             # nivel 3
│   ├── storage/              # nivel 4
│   └── api/                  # nivel 5; response_schemas.py = un JSON Schema por respuesta (J-xx)
└── browser/
    ├── ui/                   # nivel 6
    └── flows/                # niveles 7 y 8 (flujos y conteo)
```

- Los archivos llevan número (`test_01_…`) porque pytest los corre en orden alfabético y una dependencia debe correr antes que el test que la usa.
- Todo corre sin internet: los navegadores de prueba bloquean cualquier dirección que no sea el servidor local.
- Para correr dos cascadas a la vez, cambia los puertos: `DIFER_TEST_PORT_OFFSET=10`.

---

## Datos de prueba (seed)

Todas las tiendas cuentan, suben y editan fotos. Solo existen localmente. **Los PINs son falsos** y nunca se usan en `dev` ni en `prod`.

### Tiendas

| `id` | Nombre | PIN de prueba | Estado del PIN en el seed |
|---|---|---|---|
| `danubio` | Danubio | `4821` | vigente |
| `soacha_parque` | Soacha Parque | `3917` | vigente |
| `soacha_centro` | Soacha Centro | `6054` | vigente |
| `terreros` | Terreros | `7289` | vigente |
| `san_mateo` | San Mateo | `5136` | **vencido**: es el PIN de ayer (para probar `pin_expired`) |

### Conjunto `pestaninas` — 18 productos

| Id interno | Códigos de barras (normalizados) | Código viejo | Nombre | Marca |
|---|---|---|---|---|
| `DF0001` | — | P303 | Primer Pestañas Esika | Esika |
| `DF0002` | `200118939` | P1532 | Mascara De Pestañas Magnetic Lash | Cyzone |
| `DF0003` | `200109566` | P1533 | Mascara De Pestañas Max Volume Lash | Cyzone |
| `DF0004` | `200119225` | P545 | Mascara de pestañas Ultra Curl Lash Studio Look | Cyzone |
| `DF0005` | `200116082` | P426 | Mega Benefit Mega Mascara de Pestañas | Esika |
| `DF0006` | — | P460 | Mega Full Curve Mascara de Pestañas a Prueba de Agua | Esika |
| `DF0007` | `200117468` | P1129 | Mega Full Size Máscara de Pestañas a Prueba de Agua | Esika |
| `DF0008` | `200117467` | P1128 | Mega Full Size Máscara de Pestañas Fácil Retirado | Esika |
| `DF0009` | `200121137` | P1130 | Mega Full Volume 4D Máscara de Pestañas | Esika |
| `DF0010` | `200116194` | P1131 | Mega Full Volume Máscara de Pestañas | Esika |
| `DF0011` | `200116110` | P1132 | Mega Tubing Extensions Máscara de Pestañas | Esika |
| `DF0012` | `200105071` | P164 | Máscara tratante y sérum para pestañas 6 g | Lbel |
| `DF0013` | — | P477 | Mega Black Mascara de Pestañas | Maquillaje |
| `DF0014` | `14373` | P157 | Mascara De Pestañas Crece Extreme | Yanbal |
| `DF0015` | `14390` | P1583 | Mascara De Pestañas Iron Infinity | Yanbal |
| `DF0016` | `14157` | P1581 | Mascara De Pestañas Super Lift | Yanbal |
| `DF0017` | `14158` | P1582 | Mascara De Pestañas Ultra Resist | Yanbal |
| `DF0018` | `13768` | P535 | Mascara De Pestañas XL | Yanbal |

Para probar códigos repetidos, algunos tests agregan un producto extra `DF9001` que comparte `200118939` con `DF0002`. **No** forma parte del seed normal.

---

## Nivel 1 · Unitarios (U)

Funciones puras, sin red ni base de datos. Corre en segundos. `tests/backend/unit/`

| ID | Qué revisa | Depende de | Estado |
|---|---|---|---|
| **Productos** ||||
| U-01 | `normalize_barcode("00200117467")` → `"200117467"`; `"0014373"` → `"14373"` | — | ✅ |
| U-02 | `normalize_barcode` rechaza vacío, espacios o letras → `InvalidBarcode` | U-01 | ✅ |
| U-03 | `is_internal_id`: `"DF0001"` sí; `"P303"`, `"200118939"`, `"DF1"` no | — | ✅ |
| U-04 | `next_internal_id("DF0018")` → `"DF0019"` | U-03 | ✅ |
| U-05 | `classify_code`: `"DF0002"` → id interno; `"0014373"` → código de barras `"14373"`; `"P1532"` → código viejo | U-01, U-03 | ✅ |
| U-06 | Seed del catálogo: 18 ids únicos con formato válido, ningún código de barras empieza por `DF`, y `DF0001`, `DF0006` y `DF0013` sin código de barras | U-01, U-03 | ✅ |
| **PIN** ||||
| U-07 | `validate_pin_format`: `"4821"` válido; `"482"`, `"48a1"`, `"48210"`, `""` → `InvalidPinFormat` | — | ✅ |
| U-08 | `hash_pin` / `verify_pin`: el PIN correcto pasa, otro falla, y el hash no contiene el PIN | U-07 | ✅ |
| U-09 | `is_pin_expired(expires_at, now)`: un segundo antes no vence; un segundo después sí | — | ✅ |
| U-10 | `register_failure`: los intentos 1 a 4 descuentan `attempts_left`; el 5.º pone `locked_until = now + 15 min` | — | ✅ |
| U-11 | `create_token` → `read_token` devuelve `store_id`, `photo_set_ids` y `expires_at` (la medianoche de hoy, hora Colombia) | — | ✅ |
| U-12 | Token vencido → `SessionExpired` | U-11 | ✅ |
| U-13 | Token con la firma alterada → `InvalidToken` | U-11 | ✅ |
| U-14 | `generate_daily_pins` da un PIN de 4 dígitos distinto para cada tienda, y nunca uno trivial (`0000`, `1111`, `1234`, `4321`) | U-07 | ✅ |
| **Fotos** ||||
| U-15 | `validate_photo_kind`: `wrapped`, `unwrapped`, `open` y `barcode` válidos; `selfie` → `InvalidPhotoKind` | — | ✅ |
| U-16 | `validate_upload`: jpeg, png, webp y heic válidos; `application/pdf` → `NotAnImage`; 15 MB + 1 byte → `PhotoTooLarge` | — | ✅ |
| U-17 | `build_photo_key("DF0002", "wrapped", 2026-11-28 10:15:00Z, "image/jpeg")` → `"DF0002/wrapped/20261128T101500Z-3f9a.jpg"` | U-15 | ✅ |
| U-18 | `parse_photo_key` hace lo inverso; un formato ajeno (`../x.jpg`) → `InvalidPhotoKey` | U-17 | ✅ |
| U-19 | `pin_expires_at(now)` → la medianoche siguiente en hora Colombia (`2026-11-28 10:15` → `2026-11-29T05:00:00Z`) | U-09 | ✅ |
| **Respuestas** ||||
| U-20 | `error_response`: cada excepción produce **un** estado HTTP y **un** código (ver tabla de errores) | — | ✅ |
| U-21 | Cada ejemplo JSON de este README cumple su schema en `backend/api/response_schemas.py` (así el README no se desactualiza) | — | ✅ |
| U-22 | `PhotoSkip` solo acepta `not_needed` o `not_found` (otro → `InvalidSkipReason`) y un `kind` válido | U-15 | ✅ |

---

## Nivel 2 · Entorno local (E)

Prepara lo que usan los niveles siguientes. `tests/environment/`

| ID | Qué revisa | Depende de | Estado |
|---|---|---|---|
| E-01 | La `.venv` está activa y las versiones instaladas son las de `requirements.txt` | Nivel 1 | ✅ |
| E-02 | moto arranca en `localhost:5000` y responde a DynamoDB y S3 | E-01 | ✅ |
| E-03 | Se crean las tablas y el bucket locales con el **mismo esquema** que `infra/template.yaml` | E-02 | ✅ |
| E-04 | El seed carga 5 tiendas, 5 PINs, 1 conjunto, 18 productos y 15 códigos de barras | E-03 | ✅ |
| E-05 | El servidor local responde en `localhost:8000`: `GET /api/health` → **J-01**, y sirve páginas y scripts con `Cache-Control: no-cache` | E-04 | ✅ |
| E-06 | Al terminar la corrida se borran todos los datos locales (cada corrida empieza limpia) | E-04 | ✅ |

---

## Nivel 3 · Base de datos (D)

Consultas contra DynamoDB simulado. `tests/backend/database/`

| ID | Qué revisa | Depende de | Estado |
|---|---|---|---|
| **Tiendas y PIN** ||||
| D-01 | `get_store("danubio")` → Danubio; `get_store("bosa")` → `StoreNotFound` | E-04 | ✅ |
| D-02 | `list_stores()` → las 5, ordenadas por nombre | E-04 | ✅ |
| D-03 | `save_pin` guarda el hash y la fecha de vencimiento; `get_pin` los devuelve | E-04, U-08 | ✅ |
| D-04 | `update_attempts` con `StorePin.with_failure` suma 1; al 5.º guarda `locked_until` | D-03, U-10 | ✅ |
| D-05 | Un login correcto pone `failed_attempts` en 0 | D-04 | ✅ |
| D-06 | `save_pin` (PIN del día, del script del administrador) pone los intentos en 0 y borra el bloqueo | D-04 | ✅ |
| **Productos** ||||
| D-07 | `get_product("DF0002")` → el producto; `"DF9999"` → `ProductNotFound` | E-04 | ✅ |
| D-08 | `find_products("barcode", "200118939")` → `[DF0002]`; con `DF9001` agregado → `[DF0002, DF9001]`; un código desconocido → `[]` | D-07, U-01 | ✅ |
| D-09 | `get_product_set("pestaninas")` → «Pestañinas»; `"labiales"` → `ProductSetNotFound` | E-04 | ✅ |
| D-10 | `list_products_of_set("pestaninas")` → 18, en orden de marca y nombre | D-07 | ✅ |
| **Fotos** ||||
| D-11 | `save_photo` guarda; `get_photos("DF0002")` → `[wrapped]` | D-07 | ✅ |
| D-12 | `save_photo` del mismo `kind` **reemplaza**: sigue habiendo 1 registro y la clave es la nueva | D-11 | ✅ |
| D-13 | `delete_photo` borra; borrar una inexistente → `PhotoNotFound` | D-11 | ✅ |
| D-14 | `list_slots_of_set("pestaninas")` trae las fotos de los 18 productos en **una** consulta | D-11 | ✅ |
| D-15 | `save_skip` y `save_photo` comparten la casilla: marcar «No encontré» quita la foto, subir foto quita la marca y `delete_photo` borra cualquiera | D-12, D-13 | ✅ |

---

## Nivel 4 · Fotos en S3 (S)

Bucket simulado. `tests/backend/storage/`

| ID | Qué revisa | Depende de | Estado |
|---|---|---|---|
| S-01 | `create_upload_form` devuelve `url` y `fields` con la clave, el `Content-Type` y el límite de 15 MB | E-03, U-17 | ✅ |
| S-02 | Subir un jpeg de 2 MB con ese formulario funciona | S-01 | ✅ |
| S-03 | `photo_details(key)` devuelve el tamaño y el tipo reales; una clave que no existe → `UploadNotFound` | S-02 | ✅ |
| S-04 | `photo_url(key)` arma `/photos/<key>` (relativo: la página, la API y las fotos comparten origen) | U-17 | ✅ |
| S-05 | Reemplazar una foto **no** borra el archivo anterior del bucket (se guardan los originales) | S-02 | ✅ |

> moto no siempre aplica el límite de tamaño del formulario firmado. Por eso la API **vuelve a revisar** el tamaño y el tipo al confirmar (A-20), y ese control sí se prueba localmente.

---

## Nivel 5 · API / JSON (A)

Llama al servidor local y valida el **estado HTTP + el JSON Schema** de cada respuesta. `tests/backend/api/`
Las rutas con 🔒 llevan el encabezado `Authorization: Bearer <token>`.

| ID | Petición | Espera | Depende de | Estado |
|---|---|---|---|---|
| **Salud y tiendas** |||||
| A-01 | `GET /api/health` | 200 **J-01** | E-05 | ✅ |
| A-02 | `GET /api/stores` (sin token, para la pantalla de entrada) | 200 **J-02**, 5 tiendas | D-02 | ✅ |
| **Login** |||||
| A-03 | `POST /api/sessions` con Danubio y `4821` | 200 **J-03** | D-03, U-11, U-19 | ✅ |
| A-04 | PIN incorrecto | 401 **J-04**, `attempts_left: 4` | A-03, D-04 | ✅ |
| A-05 | 5 PINs incorrectos y luego el correcto | 423 **J-05** en ambos | A-04 | ✅ |
| A-06 | PIN `48a1` | 400 **J-06**, y **no** cuenta como intento | A-03, U-07 | ✅ |
| A-07 | Tienda `bosa` | 404 **J-07** | A-03, D-01 | ✅ |
| A-08 | San Mateo con el PIN de ayer | 401 **J-08** | A-03, U-09 | ✅ |
| A-09 | 🔒 `GET /api/sessions/current` | 200 **J-09** | A-03 | ✅ |
| A-10 | `GET /api/sessions/current` sin token / con firma alterada / vencido | 401 **J-10** / **J-11** / **J-12** | A-09, U-12, U-13 | ✅ |
| A-11 | Ninguna respuesta de la API contiene el PIN ni su hash | sin coincidencias | A-03…A-10 | ✅ |
| **Productos** |||||
| A-12 | 🔒 `GET /api/product-sets/pestaninas` | 200 **J-13**, 18 productos | A-09, D-10, D-14 | ✅ |
| A-13 | 🔒 `GET /api/products/lookup?code=00200117467` · `?code=DF0001` · `?code=99999` | 200 **J-14** con `[DF0008]` · `[DF0001]` · `[]` | A-09, D-08, U-05 | ✅ |
| **Fotos** |||||
| A-14 | 🔒 Danubio: `POST /api/photos/upload-form` para `DF0002`, `wrapped` | 200 **J-15** | A-09, D-07, S-01 | ✅ |
| A-15 | 🔒 Soacha Parque pide lo mismo (todas las tiendas pueden subir) | 200 **J-15** | A-14 | ✅ |
| A-16 | 🔒 `kind: selfie` / `application/pdf` / 16 MB / `DF9999` | 400 **J-17** / 400 **J-18** / 400 **J-19** / 404 **J-20** | A-14, U-15, U-16 | ✅ |
| A-17 | 🔒 Subir con el formulario y luego `POST /api/photos` | 201 **J-21** | A-14, S-02, D-11 | ✅ |
| A-18 | 🔒 Confirmar una `photo_key` que nunca se subió | 404 **J-22** | A-17, S-03 | ✅ |
| A-19 | 🔒 Confirmar una clave manipulada (`../x.jpg`) | 400 **J-23** | A-17, U-18 | ✅ |
| A-20 | 🔒 Confirmar un archivo de 16 MB subido saltándose el formulario | 400 **J-19** | A-17, S-03 | ✅ |
| A-21 | 🔒 `GET /api/products/DF0002/photos` | 200 **J-24** | A-17 | ✅ |
| A-22 | 🔒 Soacha Parque sube y confirma otra foto `wrapped` para `DF0002` (la de Danubio) | **J-24** muestra solo la nueva | A-21, D-12 | ✅ |
| A-23 | 🔒 `DELETE /api/products/DF0002/photos/wrapped`, dos veces | 204 la 1.ª, 404 **J-25** la 2.ª | A-21, D-13 | ✅ |
| A-24 | Todas las respuestas traen `Content-Type: application/json; charset=utf-8` (menos el 204) | — | A-01…A-23 | ✅ |
| A-25 | 🔒 `POST /api/counts` con el conteo de Danubio del día | 201 **J-30** | A-09 | ✅ |
| A-26 | 🔒 Enviar otra versión del mismo conteo: no se duplica y `GET` muestra la segunda | 201 **J-30**, después 200 **J-31** con la segunda versión | A-25 | ✅ |
| A-27 | 🔒 Soacha Parque lee el conteo de Danubio | 403 **J-16** | A-25 | ✅ |
| A-28 | 🔒 Producto desconocido o unidades negativas: `POST /api/counts` → 400 **J-27**; `GET` de un día que nunca se envió → 404 **J-26** | 400 **J-27** / 404 **J-26** | A-25 | ✅ |
| A-29 | 🔒 `POST /api/products/DF0002/photos/barcode/skip` con `not_needed`; con `lazy`; con `kind: selfie`; luego subir la foto `barcode` | 200 **J-28** / 400 **J-29** / 400 **J-17**; **J-13** muestra la marca y después solo la foto | A-23 | ✅ |

---

## Nivel 6 · Pantallas (I)

Playwright con viewport de celular (Pixel 7) contra `localhost:8000`. `tests/browser/ui/`

| ID | Qué revisa | Depende de | Estado |
|---|---|---|---|
| **Entrada** ||||
| I-01 | La pantalla de entrada muestra las 5 tiendas | A-02 | ✅ |
| I-02 | Tocar una tienda abre 4 casillas y un teclado numérico en pantalla; el teclado físico también sirve | I-01 | ✅ |
| I-03 | Con el PIN correcto entra solo al completar los 4 números y muestra «Hola Danubio 👋» con «Contar pestañinas» y «Subir fotos» | I-02, A-03 | ✅ |
| I-04 | Con un PIN incorrecto las casillas se sacuden, se limpian y muestra «PIN incorrecto. Te quedan 4 intentos» (y «Te queda 1 intento» en el 4.º) | I-02, A-04 | ✅ |
| I-05 | Con la tienda bloqueada muestra la hora de desbloqueo, desactiva el teclado y la lista de tiendas muestra un candado | I-04, A-05 | ✅ |
| I-06 | Con el PIN vencido muestra «Ese PIN ya venció. Pide el de hoy al administrador» | I-02, A-08 | ✅ |
| I-07 | Recargar la página mantiene la sesión (el token queda en `localStorage`) | I-03 | ✅ |
| I-08 | A la medianoche el token vence y vuelve a la entrada con un aviso | I-07, A-10 | ✅ |
| I-09 | «Salir» borra el token y vuelve a la entrada | I-03 | ✅ |
| **Fotos** ||||
| I-10 | Danubio ve los 18 productos, «0/18 completos» y filtros por marca (Cyzone → 3) | I-03, A-12 | ✅ |
| I-11 | Soacha Parque ve las mismas fotos con los botones de subir, cambiar y quitar | I-03, A-12 | ✅ |
| I-12 | Elegir «Con envoltorio» → elegir imagen → vista previa → «Foto guardada»; el contador avanza al tener las 4 casillas | I-10, A-17 | ✅ |
| I-13 | Elegir un PDF muestra «El archivo no es una imagen» | I-12, A-16 | ✅ |
| I-14 | Si se corta la red al subir: mensaje + «Reintentar», y la foto elegida no se pierde | I-12 | ✅ |
| I-15 | Reemplazar una foto pide confirmación en una hoja propia de la app (no un `confirm()` del navegador) | I-12, A-22 | ✅ |
| I-16 | «Quitar foto» la borra: el espacio vuelve a «+» y el producto deja de estar completo | I-12, A-23 | ✅ |
| I-17 | El filtro «Faltan fotos» muestra solo los productos incompletos | I-12 | ✅ |
| I-18 | Escribir o escanear `00200117467` resalta la fila de `DF0008`; con código repetido pregunta cuál producto es | I-10, A-13 | ✅ |
| I-19 | El modo noche se lee bien en la entrada y en las fotos (contraste WCAG AA ≥ 4.5:1) | I-03, I-10 | ✅ |
| I-20 | El «+» de una casilla vacía abre sus opciones → «No es necesario» la cierra sin foto y cuenta para completar; la ✕ la vuelve a abrir | I-12, A-29 | ✅ |
| I-21 | Arrastrar una imagen desde otra ventana o pegarla (Ctrl+V) sobre una casilla o en la zona de la hoja de opciones la sube; un texto pegado en el buscador sigue siendo texto | I-12 | ✅ |

---

## Nivel 7 · Flujos (F)

Varias tiendas al mismo tiempo, cada una en su propio navegador aislado. `tests/browser/flows/`

```mermaid
flowchart LR
  F01["F-01 las 5 entran a la vez"] --> F02["F-02 Danubio completa los 18"] --> F03["F-03 las otras 3 vigentes las ven<br/>y Soacha Parque cambia una"] --> F04["F-04 Danubio y Terreros cambian<br/>la misma foto: queda la última"]
  F01 --> F05["F-05 Soacha Centro bloqueada,<br/>las demás siguen entrando"]
  F01 --> F06["F-06 PINs del día con el script<br/>→ San Mateo entra, el de ayer no"]
```

| ID | Qué revisa | Depende de | Estado |
|---|---|---|---|
| F-01 | Las 4 tiendas con PIN vigente entran a la vez y cada una ve **su** nombre (las sesiones no se cruzan); San Mateo ve «PIN vencido» | Nivel 6 | ✅ |
| F-02 | Danubio sube `wrapped`, `unwrapped` y `open` de los 18 productos y marca `barcode` como «No es necesario» → «18/18 completos» | F-01, I-12 | ✅ |
| F-03 | Soacha Parque, Soacha Centro y Terreros ven las mismas 54 fotos; Soacha Parque cambia la de `DF0005` y Danubio la ve al recargar | F-02, I-11 | ✅ |
| F-04 | Danubio y Terreros cambian la foto `wrapped` de `DF0002` casi al mismo tiempo: queda la última y las dos tiendas ven la misma | F-03 | ✅ |
| F-05 | 5 PINs incorrectos en Soacha Centro la bloquean; las otras siguen entrando sin problema | F-01 | ✅ |
| F-06 | `scripts/daily_pins.py` crea los 5 PINs del día y arma el texto para enviarlos → San Mateo entra con el nuevo; el PIN de ayer ya no sirve | F-01, D-06, U-14 | ✅ |

---

## Nivel 8 · Conteo (C)

El conteo se guarda primero en el celular (`localStorage`) y se envía al servidor 1,5 s después de cada cambio. `tests/browser/flows/test_counts.py`

| ID | Qué revisa | Depende de | Estado |
|---|---|---|---|
| C-00 | Las tiendas cuentan el mismo conjunto (`pestaninas`, 18 productos) | — | ✅ |
| C-01 | Sin red, el conteo queda en `localStorage` y la pantalla dice «Sin señal»; al volver la red se envía solo | C-00 | ✅ |
| C-02 | Al volver la red, `POST /api/counts` sincroniza → 201 **J-30** | C-01 | ✅ |
| C-03 | Un celular sin conteo de hoy primero trae el del servidor; seguir contando reemplaza, **no** duplica ni borra lo de otro celular | C-02 | ✅ |
| C-04 | 🔒 `GET /api/counts/danubio/pestaninas/2026-11-28` → 200 **J-31** | C-02 | ✅ |
| C-05 | El stock esperado es 0 en todos, así que la diferencia es igual al conteo | C-04 | ✅ |
| C-06 | El botón de WhatsApp arma el mismo texto que hoy (con emojis), aunque el servidor no responda | C-00 | ✅ |
| C-07 | Una tienda no puede leer el conteo de otra → 403 **J-16** (escribir no puede: la tienda sale del token) | C-02 | ✅ |

**Fuera de alcance por ahora**: revisión del conteo por el administrador.

---

## Catálogo de JSON

Reglas para todas las respuestas:
- Nombres completos en inglés y `snake_case`; fechas ISO 8601 en UTC (`2026-11-28T10:15:00Z`).
- **Nunca `null`**: lo que no existe no se envía, o va como una lista vacía.
- Los errores siempre tienen `error` (un código en texto, nunca un número) y `message` (en español, listo para mostrar). Solo algunos agregan un campo extra.

### Salud y tiendas

**J-01** · `GET /api/health` → 200
```json
{ "status": "ok", "stage": "local" }
```

**J-02** · `GET /api/stores` → 200
```json
{
  "stores": [
    { "id": "danubio", "name": "Danubio" },
    { "id": "san_mateo", "name": "San Mateo" },
    { "id": "soacha_centro", "name": "Soacha Centro" },
    { "id": "soacha_parque", "name": "Soacha Parque" },
    { "id": "terreros", "name": "Terreros" }
  ]
}
```

### Login

Petición · `POST /api/sessions`
```json
{ "store_id": "danubio", "pin": "4821" }
```

**J-03** → 200
```json
{
  "token": "eyJhbGciOiJIUzI1NiJ9.eyJzdG9yZV9pZCI6ImRhbnViaW8ifQ.firma",
  "expires_at": "2026-11-29T05:00:00Z",
  "store": { "id": "danubio", "name": "Danubio" },
  "photo_set_ids": ["pestaninas"]
}
```
`expires_at` es la medianoche de hoy en Colombia (05:00 UTC del día siguiente), igual que el PIN.

**J-04** → 401
```json
{ "error": "wrong_pin", "message": "PIN incorrecto. Te quedan 4 intentos", "attempts_left": 4 }
```

**J-05** → 423
```json
{ "error": "store_locked", "message": "Demasiados intentos. Intenta de nuevo a las 10:30", "locked_until": "2026-11-28T15:30:00Z" }
```

**J-06** → 400
```json
{ "error": "invalid_pin_format", "message": "El PIN son 4 números" }
```

**J-07** → 404
```json
{ "error": "store_not_found", "message": "Esa tienda no existe" }
```

**J-08** → 401
```json
{ "error": "pin_expired", "message": "Ese PIN ya venció. Pide el de hoy al administrador" }
```

**J-09** · 🔒 `GET /api/sessions/current` → 200 (igual a J-03, sin el token)
```json
{
  "expires_at": "2026-11-29T05:00:00Z",
  "store": { "id": "danubio", "name": "Danubio" },
  "photo_set_ids": ["pestaninas"]
}
```

**J-10** → 401
```json
{ "error": "missing_token", "message": "Inicia sesión para continuar" }
```

**J-11** → 401
```json
{ "error": "invalid_token", "message": "Tu sesión no es válida. Inicia sesión de nuevo" }
```

**J-12** → 401
```json
{ "error": "session_expired", "message": "Tu sesión terminó. Inicia sesión de nuevo" }
```

### Productos

**J-13** · 🔒 `GET /api/product-sets/pestaninas` → 200 (se muestran 2 de los 18)
```json
{
  "id": "pestaninas",
  "name": "Pestañinas",
  "products": [
    {
      "id": "DF0001",
      "barcodes": [],
      "legacy_code": "P303",
      "name": "Primer Pestañas Esika",
      "brand": "Esika",
      "photos": [],
      "skips": []
    },
    {
      "id": "DF0002",
      "barcodes": ["200118939"],
      "legacy_code": "P1532",
      "name": "Mascara De Pestañas Magnetic Lash",
      "brand": "Cyzone",
      "photos": [
        { "kind": "wrapped", "url": "/photos/DF0002/wrapped/20261128T101500Z-3f9a.jpg", "uploaded_at": "2026-11-28T10:15:00Z", "uploaded_by": "danubio" }
      ],
      "skips": [
        { "kind": "barcode", "reason": "not_needed", "marked_at": "2026-11-28T10:16:00Z", "marked_by": "danubio" }
      ]
    }
  ]
}
```

**J-14** · 🔒 `GET /api/products/lookup?code=00200117467` → 200
```json
{
  "code": "00200117467",
  "matched_by": "barcode",
  "products": [
    { "id": "DF0008", "name": "Mega Full Size Máscara de Pestañas Fácil Retirado", "brand": "Esika" }
  ]
}
```
Si no encuentra nada: `"products": []` (no es un error). `matched_by` puede ser `barcode`, `internal_id` o `legacy_code`.

### Fotos

Petición · 🔒 `POST /api/photos/upload-form`
```json
{ "product_id": "DF0002", "kind": "wrapped", "content_type": "image/jpeg", "size_bytes": 2340000 }
```

**J-15** → 200
```json
{
  "photo_key": "DF0002/wrapped/20261128T101500Z-3f9a.jpg",
  "upload": {
    "url": "http://localhost:5000/difer-local-photos",
    "fields": {
      "key": "DF0002/wrapped/20261128T101500Z-3f9a.jpg",
      "Content-Type": "image/jpeg",
      "policy": "eyJjb25kaXRpb25zIjpbXX0=",
      "x-amz-signature": "3f1a…"
    }
  },
  "expires_in_seconds": 300,
  "max_size_bytes": 15728640
}
```

**J-16** → 403
```json
{ "error": "not_your_store", "message": "Solo puedes ver el conteo de tu tienda" }
```

**J-17** → 400
```json
{ "error": "invalid_photo_kind", "message": "La foto debe ser «Con envoltorio», «Sin envoltorio», «Destapada» o «Código de barras»" }
```

**J-18** → 400
```json
{ "error": "not_an_image", "message": "El archivo no es una imagen" }
```

**J-19** → 400
```json
{ "error": "photo_too_large", "message": "La foto pesa más de 15 MB", "max_size_bytes": 15728640 }
```

**J-20** → 404
```json
{ "error": "product_not_found", "message": "Ese producto no existe" }
```

Petición · 🔒 `POST /api/photos`
```json
{ "photo_key": "DF0002/wrapped/20261128T101500Z-3f9a.jpg" }
```

**J-21** → 201
```json
{
  "product_id": "DF0002",
  "kind": "wrapped",
  "url": "/photos/DF0002/wrapped/20261128T101500Z-3f9a.jpg",
  "uploaded_at": "2026-11-28T10:15:00Z",
  "uploaded_by": "danubio"
}
```

**J-22** → 404
```json
{ "error": "upload_not_found", "message": "La foto no llegó. Intenta subirla de nuevo" }
```

**J-23** → 400
```json
{ "error": "invalid_photo_key", "message": "La referencia de la foto no es válida" }
```

**J-24** · 🔒 `GET /api/products/DF0002/photos` → 200
```json
{
  "product_id": "DF0002",
  "photos": [
    { "kind": "wrapped", "url": "/photos/DF0002/wrapped/20261128T101500Z-3f9a.jpg", "uploaded_at": "2026-11-28T10:15:00Z", "uploaded_by": "danubio" }
  ]
}
```

🔒 `DELETE /api/products/DF0002/photos/wrapped` → 204 (sin cuerpo; también quita una marca «No es necesario» / «No encontré»)

**J-25** → 404
```json
{ "error": "photo_not_found", "message": "Ese producto no tiene foto «Con envoltorio»" }
```

Petición · 🔒 `POST /api/products/DF0002/photos/barcode/skip` (la casilla queda cerrada sin foto; subir una foto o el `DELETE` de abajo la abren de nuevo)
```json
{ "reason": "not_needed" }
```
`reason`: `not_needed` («No es necesario») o `not_found` («No encontré»).

**J-28** → 200
```json
{ "product_id": "DF0002", "kind": "barcode", "reason": "not_needed", "marked_at": "2026-11-28T10:16:00Z", "marked_by": "danubio" }
```

**J-29** → 400
```json
{ "error": "invalid_skip_reason", "message": "Elige «No es necesario» o «No encontré»" }
```

### Conteo

Petición · 🔒 `POST /api/counts`
```json
{
  "set_id": "pestaninas",
  "date": "2026-11-28",
  "counted_at": "2026-11-28T14:02:00Z",
  "items": [
    { "product_id": "DF0002", "labeled": 3, "unlabeled": 1 },
    { "product_id": "DF0013", "labeled": 0, "unlabeled": 2 }
  ]
}
```

**J-30** → 201
```json
{
  "store_id": "danubio",
  "set_id": "pestaninas",
  "date": "2026-11-28",
  "counted_products": 2,
  "total_products": 18,
  "total_units": 6,
  "labels_to_print": 3,
  "saved_at": "2026-11-28T14:02:03Z"
}
```

**J-26** · 🔒 `GET /api/counts/terreros/pestaninas/2026-11-28` sin conteo enviado → 404
```json
{ "error": "count_not_found", "message": "Esa tienda no ha enviado el conteo de ese día" }
```

**J-27** · 🔒 `POST /api/counts` con unidades negativas o productos de otro conjunto → 400
```json
{ "error": "invalid_count", "message": "Las unidades deben ser números enteros desde 0" }
```

**J-31** · 🔒 `GET /api/counts/danubio/pestaninas/2026-11-28` → 200
```json
{
  "store_id": "danubio",
  "set_id": "pestaninas",
  "date": "2026-11-28",
  "items": [
    { "product_id": "DF0002", "labeled": 3, "unlabeled": 1, "expected": 0, "difference": 4 },
    { "product_id": "DF0013", "labeled": 0, "unlabeled": 2, "expected": 0, "difference": 2 }
  ],
  "missing_product_ids": ["DF0001", "DF0003", "DF0004", "DF0005", "DF0006", "DF0007", "DF0008", "DF0009", "DF0010", "DF0011", "DF0012", "DF0014", "DF0015", "DF0016", "DF0017", "DF0018"],
  "saved_at": "2026-11-28T14:02:03Z"
}
```

---

## Tabla de errores

Una excepción equivale a un código y a un estado HTTP (lo revisa U-20).

| Excepción | `error` | HTTP | JSON |
|---|---|---|---|
| `InvalidPinFormat` | `invalid_pin_format` | 400 | J-06 |
| `StoreNotFound` | `store_not_found` | 404 | J-07 |
| `WrongPin` | `wrong_pin` | 401 | J-04 |
| `StoreLocked` | `store_locked` | 423 | J-05 |
| `PinExpired` | `pin_expired` | 401 | J-08 |
| `MissingToken` | `missing_token` | 401 | J-10 |
| `InvalidToken` | `invalid_token` | 401 | J-11 |
| `SessionExpired` | `session_expired` | 401 | J-12 |
| `NotYourStore` | `not_your_store` | 403 | J-16 |
| `InvalidPhotoKind` | `invalid_photo_kind` | 400 | J-17 |
| `InvalidSkipReason` | `invalid_skip_reason` | 400 | J-29 |
| `NotAnImage` | `not_an_image` | 400 | J-18 |
| `PhotoTooLarge` | `photo_too_large` | 400 | J-19 |
| `ProductNotFound` | `product_not_found` | 404 | J-20 |
| `UploadNotFound` | `upload_not_found` | 404 | J-22 |
| `InvalidPhotoKey` | `invalid_photo_key` | 400 | J-23 |
| `PhotoNotFound` | `photo_not_found` | 404 | J-25 |
| `InvalidBarcode` | `invalid_barcode` | 400 | — |
| `CountNotFound` | `count_not_found` | 404 | J-26 |
| `InvalidCount` | `invalid_count` | 400 | J-27 |
| `InvalidRequest` | `invalid_request` | 400 | — |
| `RouteNotFound` | `route_not_found` | 404 | — |
| `ProductSetNotFound` | `product_set_not_found` | 404 | — |

---

## Resumen

| Nivel | Tests | Fase |
|---|---|---|
| 1 · Unitarios | 22 | Login + fotos |
| 2 · Entorno | 6 | Login + fotos |
| 3 · Base de datos | 15 | Login + fotos |
| 4 · S3 | 5 | Fotos |
| 5 · API / JSON | 29 | Login + fotos |
| 6 · Pantallas | 21 | Login + fotos |
| 7 · Flujos | 6 | Login + fotos |
| 8 · Conteo | 8 | Conteo |
| **Total** | **112** | |
