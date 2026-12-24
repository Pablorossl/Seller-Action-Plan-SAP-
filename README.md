# Seller Action Plan (SAP)

Aplicación web para documentar y seguir planes de mejora de vendedores de marketplace a partir de indicadores de calidad. Proyecto Final del Máster en Desarrollo Full Stack de ConquerBlocks.

**Estado: aplicación pública validada; entrega académica preparada, con vídeo real y entrega personal pendientes.** Consulta el [índice de entrega](docs/entrega-academica-final-2026-11-03.md), la [memoria PDF](docs/memoria-pfm.pdf), el [Word editable](docs/memoria-pfm.docx) y la [matriz de cumplimiento](docs/trazabilidad-requisitos.md).

Código desplegado: **`97b4bff55a07b8fd3c71b05740748db5bf63438b`**. Documentación pública posterior de partida: **`575c6c9`**. Esta revisión académica es local y no implica push ni redespliegue. Rectificaciones con historial (F01), fechas observadas válidas (F02) y cierre histórico (F03) están documentados en la [memoria](docs/memoria-pfm.md) y el [acta pública](docs/verificacion-publica.md).

Dashboard operativo, vendedores con búsqueda y ficha individual, planes con varios indicadores, acciones, revisiones y cierre desde React integrado con Django. Los informes de [Fase 1](docs/fase-1.md), [Fase 2](docs/fase-2.md) y [Fase 3](docs/fase-3.md) conservan las decisiones y evidencias históricas. [SAP público](https://sap-bice.vercel.app) utiliza Vercel Hobby + Neon Free, con presupuesto de 0 € dentro de sus condiciones y cuotas.

Proyecto académico independiente: no es una aplicación oficial de PcComponentes ni de Mirakl. SAP no suspende tiendas, no bloquea pagos ni tramita reaperturas. Se utilizan exclusivamente datos ficticios y reproducibles.

## Índice

- [Problema que resuelve](#problema-que-resuelve)
- [Solución propuesta](#solución-propuesta)
- [Objetivos](#objetivos)
- [Funcionalidades y estado](#funcionalidades-y-estado)
- [Tecnologías](#tecnologías)
- [Arquitectura](#arquitectura)
- [Estructura](#estructura)
- [Requisitos previos](#requisitos-previos)
- [Instalación](#instalación)
- [Variables de entorno](#variables-de-entorno)
- [Base de datos](#base-de-datos)
- [Ejecución local](#ejecución-local)
- [API](#api)
- [Usuarios y permisos](#usuarios-y-permisos)
- [Seguridad](#seguridad)
- [Testing](#testing)
- [Despliegue](#despliegue)
- [Roadmap](#roadmap)
- [Demo y documentación académica](#demo-y-documentación-académica)
- [Cumplimiento académico](#cumplimiento-académico)
- [Referencias](#referencias)
- [Autoría y licencia](#autoría-y-licencia)

## Problema que resuelve

Las plataformas de marketplace permiten consultar indicadores operativos, pero el análisis de causas, las responsabilidades y la revisión de compromisos requieren seguimiento estructurado. La información dispersa dificulta comprobar qué se hizo y si mejoraron los resultados.

## Solución propuesta

SAP propone complementar estos sistemas con un registro de indicadores, planes correctivos y preventivos, acciones con responsables y revisiones históricas. Sus usuarios principales son agentes de Marketplace Support, account managers y administradores. No requiere una cuenta para cada vendedor en el MVP: la operativa inicial es interna y cada agente accede a sus vendedores asignados.

## Objetivos

**Objetivo general:** construir una herramienta que permita relacionar las desviaciones de calidad de un vendedor con acciones de mejora y resultados verificables.

| Objetivo medible | Evidencia prevista o disponible |
| --- | --- |
| Evaluar los cinco criterios MQC con sus límites exactos | Servicio de clasificación y pruebas de fronteras implementados |
| Restringir cada agente a sus vendedores | Consultas filtradas y pruebas de acceso implementadas |
| Mostrar datos persistidos en Django y React | Plantillas HTML y dashboard, vendedores y planes en React implementados |
| Vincular cada plan con responsables, acciones y revisión | Implementado en React y Django Admin; demo 6% → 4,5% → 3% y pruebas del flujo completo |
| Reproducir la instalación y demostrar el flujo completo | Dependencias fijadas, flujo público aceptado y memoria PDF/Word revisada; vídeo real pendiente |

## Funcionalidades y estado

| Estado | Funcionalidades |
| --- | --- |
| Implementado | Login/logout, grupos, vendedores asignados, API y React de vendedores/indicadores, políticas versionadas, clasificación informativa, planes con varios indicadores, acciones, revisiones históricas, cierre autorizado y dos demos idempotentes, migraciones y pruebas |
| Fase 3, antecedente | PostgreSQL local, concurrencia, seguridad, Gunicorn y receta Render; sus evidencias conservan el alcance histórico |
| Publicación validada | Vercel Hobby/Neon Free, CI del SHA exacto, flujo público, F01–F03, persistencia y restauración aislada; filtros y paginación públicos completados |
| Fase 2 | Dashboard con datos persistidos, fichas de vendedores, búsqueda y paginación, API de planes, formularios React, acciones, revisiones y cierre autorizado |
| Pendiente académico | Vídeo accesible, segunda red independiente, revisión personal, entrega y defensa |

Las métricas son observaciones registradas, **no cálculos sobre pedidos importados**. La interfaz indica su canal y periodo; una observación histórica no representa automáticamente la situación actual. Las reglas y el tratamiento del periodo se explican en [dominio](docs/dominio.md).

## Tecnologías

Dependencias fijadas del repositorio y entornos comprobados; la memoria distingue las pruebas históricas y la publicación del 03/11/2026:

| Tecnología | Versión | Función y justificación |
| --- | --- | --- |
| Python | 3.12.4 verificada | Runtime disponible; para nuevas instalaciones, usar el último parche de Python 3.12 |
| Django | 5.2.18 LTS | Backend académico, ORM, plantillas, autenticación, validación y tests |
| Django REST Framework | 3.18.3 | Serialización, permisos y API paginada |
| django-environ | 0.14.0 | Lectura de `.env` y configuración de la URL de base de datos |
| React / React DOM | 19.3.1 | Interfaz operativa que consulta y escribe en Django mediante Fetch |
| Vite | 7.3.7 | Desarrollo y compilación; rama mantenida, compatible con npm disponible |
| @vitejs/plugin-react | 5.2.0 | Soporte JSX y actualización durante el desarrollo |
| SQLite | Incluida en Python | Base local sin servicios adicionales |
| PostgreSQL / psycopg | Neon y recuperación: 18; CI: 16; QA histórico: 14.24 / driver 3.3.6 | Persistencia externa y bloqueos reales, sin confundir entornos |
| WhiteNoise | 6.12.0 | Ejecución local y receta histórica; en Vercel los estáticos se sirven desde CDN |
| Gunicorn | 26.2.0 | QA local y receta Render histórica; Vercel ejecuta WSGI sin ese comando de arranque |
| django-axes | 8.3.1 | Bloqueo persistente de intentos de login |
| tzdata | 2026.5 | Zona horaria disponible también en Windows |
| unittest Django / node:test | Incluidos | Pruebas sin instalar otro framework |

`backend/requirements.txt` fija también las dependencias transitivas. `requirements.in` documenta los rangos de actualización; no sustituye al archivo fijado. npm es el único gestor JavaScript y `package-lock.json` debe conservarse.

Django 5.2 es compatible con Python 3.12. Vite 7.3 sigue recibiendo correcciones importantes y de seguridad según su [política de soporte](https://vite.dev/releases). npm 10.8.2 falló internamente resolviendo dependencias opcionales de Vite 8; se eligió una combinación mantenida que permite la instalación normal, sin omitir la validación de pares.

## Arquitectura

```mermaid
flowchart LR
    U[Usuario autenticado] --> H[Vista HTML Django]
    U --> R[React: dashboard, vendedores y planes]
    R -->|Fetch y cookie de sesión| API[API REST Django]
    H --> ORM[ORM Django]
    API --> P[Rol y vendedores asignados]
    P --> ORM
    ORM --> DB[(SQLite local / PostgreSQL producción)]
    API --> C[Clasificación según política versionada]
```

Django es el backend principal y gestiona sesiones, permisos y persistencia. En desarrollo Vite reenvía `/api/` y `/accounts/` a Django conservando el origen del navegador. En la compilación integrada, Django entrega `/dashboard/` y los archivos React se sirven bajo `/static/react/`. No se necesita habilitar CORS.

Se conserva `auth.User` de Django. `Seller.owner` representa la asignación inicial a un agente; `QualityMetric` almacena un indicador por vendedor, política, canal y periodo. `ThresholdPolicy` permite nuevas versiones de umbrales sin reescribir el clasificador. La app `action_plans` añade planes, acciones, objetivos vinculados a observaciones iniciales y revisiones. Consulta la [arquitectura](docs/arquitectura.md) y las [decisiones de la Fase 1](docs/fase-1.md).

## Estructura

```text
.
├── backend/
│   ├── config/              # Ajustes, rutas, vistas HTML y WSGI
│   ├── sellers/             # Vendedores, acceso, API y comando seed_demo
│   ├── quality/             # Indicadores, políticas, clasificador y API
│   ├── action_plans/        # Planes, acciones, objetivos, revisiones, servicios y Admin
│   ├── templates/           # Portal y formulario de acceso Django
│   ├── manage.py
│   ├── requirements.in
│   ├── requirements.txt
│   └── gunicorn.conf.py     # Arranque WSGI de producción
├── frontend/
│   ├── src/services/        # Fetch paginado y pruebas
│   ├── src/main.jsx         # Navegación integrada
│   ├── src/components/      # Formularios, estados, tablas y peticiones
│   ├── src/pages/           # Dashboard, vendedores y ciclo de planes
│   ├── src/styles.css
│   ├── vite.config.js
│   ├── package.json
│   └── package-lock.json
├── docs/                    # Dominio, arquitectura, PFM y verificación
├── scripts/                 # Configuración local y check de producción ficticia
├── .github/workflows/ci.yml
├── render.yaml              # Propuesta revisable con coste; no aplicada
├── .env.example
├── .gitignore
└── LICENSE
```

`.venv/`, `.env`, `backend/db.sqlite3`, `frontend/node_modules/`, `frontend/dist/` y `backend/staticfiles/` se generan localmente y no se versionan.

## Requisitos previos

- Git y Python 3.12 con `venv` y pip. Versión comprobada: Python 3.12.4, pip 24.2 inicial.
- Node.js **22.12+ LTS o 24 LTS recomendado** y npm. Se verificaron Node 20.20.2 / npm 10.8.2 y Node 22.19.0 ya instalado. `.nvmrc` selecciona la rama 22 para quien use nvm. Usar el último parche mantenido: Node 20 está fuera de soporte y no debe elegirse para producción. [Calendario oficial](https://nodejs.org/en/about/previous-releases).
- Un navegador moderno. PostgreSQL no es necesario para el arranque local.

No se requiere instalar herramientas globales, Docker, Redis ni una API de Mirakl. Los comandos siguientes parten de una terminal normal y crean un entorno Python local al repositorio.

## Instalación

### Linux / macOS

```bash
git clone https://github.com/Pablorossl/Seller-Action-Plan-SAP-.git
cd Seller-Action-Plan-SAP-
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python scripts/configure_env.py
cd frontend
npm ci
cd ..
```

En Debian/Ubuntu, si falta `venv`, instala el paquete correspondiente a tu Python con el gestor del sistema antes de continuar. En macOS, `python3` debe corresponder a Python 3.12.

### Windows PowerShell

```powershell
git clone https://github.com/Pablorossl/Seller-Action-Plan-SAP-.git
Set-Location Seller-Action-Plan-SAP-
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python scripts/configure_env.py
Set-Location frontend
npm ci
Set-Location ..
```

Si PowerShell no permite activar scripts, utiliza directamente `.\.venv\Scripts\python.exe` en lugar de `python` en los comandos posteriores; no es necesario cambiar la política global del equipo.

El script crea `.env` desde `.env.example`, genera una clave aleatoria sin mostrarla y conserva un `.env` ya existente. Como alternativa, copia el ejemplo (`cp .env.example .env` o `Copy-Item .env.example .env`) y asigna una clave generada con `python -c "import secrets; print(secrets.token_urlsafe(64))"`. No dejes la clave vacía.

## Variables de entorno

Django lee `.env` en la raíz o, si no existe, `.env.local`. Las variables del proceso tienen prioridad. En Vercel sólo se utilizan las variables del proyecto, sin leer archivos de entorno locales. Ninguna variable de secreto debe exponerse mediante `VITE_*`.

| Variable | Desarrollo | Producción |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Clave aleatoria generada localmente; mínimo 50 caracteres | Nueva clave privada, distinta por entorno |
| `DJANGO_DEBUG` | `True` | `False`; valor predeterminado si se omite |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Dominios reales sin esquema, separados por comas; evitar `*` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Orígenes HTTPS exactos; nunca comodines generales |
| `DATABASE_URL` | Vacía: `backend/db.sqlite3` | URL PostgreSQL privada; p. ej. `postgresql://usuario:CLAVE@host:5432/sap?sslmode=require` |
| `DATABASE_URL_UNPOOLED` | Opcional para administrar Neon con `scripts/neon_manage.py` | Conexión directa privada para migraciones; el servidor utiliza `DATABASE_URL` pooled |
| `DJANGO_TRUST_PROXY` | `False` | `True` solamente si el proxy confiable reescribe `X-Forwarded-Proto` |
| `RENDER_EXTERNAL_HOSTNAME` | No necesario | Render lo proporciona; host y origen HTTPS exactos |
| `SAP_DEMO_MODE` | `False` | `True` sólo para la carga ficticia explícita; después `False` |
| `WEB_CONCURRENCY` / `PORT` | No necesarios para runserver | Dos workers por defecto / puerto asignado por proveedor |

Producción rechaza SQLite, requiere clave y activa cookies seguras, redirección HTTPS y HSTS. La verificación estática con valores ficticios no prueba la disponibilidad del servicio de base de datos.

## Base de datos

Con el entorno virtual activo, desde la raíz:

```bash
cd backend
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo --owner TU_USUARIO
```

Sustituye `TU_USUARIO` por el nombre que acabas de crear. La contraseña se introduce interactivamente y nunca se incluye en el repositorio. `seed_demo` añade el grupo `Marketplace Agent` al usuario indicado y crea **dos vendedores, siete políticas y catorce observaciones** ficticias de septiembre de 2026. Puede repetirse sin duplicar datos; no reasigna una demo de otro usuario. Solo funciona con `DEBUG=True` y no crea contraseñas ni usuarios.

Para dar de alta a un agente, abre **Gestión de usuarios** con una cuenta administradora. Crea la cuenta y comparte el nombre de usuario generado y la contraseña inicial. SAP exigirá cambiarla en el primer acceso. En **Asignación de vendedores**, busca o filtra el catálogo, selecciona los vendedores y confirma el destino. [Gestión de usuarios y asignaciones](docs/gestion-de-usuarios.md).

En cambios futuros de modelos:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
```

Revisa y versiona las migraciones junto al cambio. `PROTECT` impide borrar propietarios, vendedores, políticas o registros de planes todavía referenciados. La API devuelve `409` al intentar borrar un vendedor con histórico.

Para habilitar la gestión de planes a un usuario existente, desde `backend/`:

```bash
python manage.py configure_plan_agent --username TU_USUARIO
python manage.py seed_plan_demo --owner TU_USUARIO
```

El primer comando habilita `is_staff`, añade el grupo de agente y permisos individuales del módulo. No concede acceso administrativo a vendedores, políticas ni usuarios. Con `--interface-only` conserva `is_staff` y habilita sólo los permisos funcionales; para una cuenta nueva sin Admin usa `python manage.py create_demo_agent --username NOMBRE`. El segundo carga, solo en desarrollo, un vendedor ficticio adicional con el caso completo **6% → 4,5% → 3%**, dos acciones y cierre. Puede repetirse sin modificar el histórico. Para gestionar desde React, entra en `/dashboard/` después de compilar. El permiso `is_staff` solo es necesario para Admin; la [guía de Fase 1](docs/fase-1.md) explica también cómo crear el recorrido manualmente.

## Ejecución local

**Terminal 1**, entorno virtual activo, directorio `backend/`:

```bash
python manage.py runserver 127.0.0.1:8000
```

**Terminal 2**, directorio `frontend/`:

```bash
npm run dev
```

| URL | Uso |
| --- | --- |
| `http://127.0.0.1:8000/` | Acceso al dashboard con la sesión Django |
| `http://127.0.0.1:8000/portal/` | Lista HTML de tiendas asignadas |
| `http://127.0.0.1:8000/dashboard/` | Aplicación operativa de la Fase 2; requiere `npm run build` |
| `http://127.0.0.1:8000/admin/` | Administración; requiere usuario autorizado |
| `http://127.0.0.1:5173/static/react/` | React en desarrollo; redirige al login si la sesión ha caducado |
| `http://127.0.0.1:8000/api/sellers/` | JSON de los vendedores accesibles para la sesión |

Utiliza `127.0.0.1` de forma consistente: `localhost` y `127.0.0.1` mantienen cookies distintas. Accede desde el enlace del propio frontend para establecer su sesión mediante el proxy.

Para verificar el frontend compilado bajo Django:

```bash
# Desde la raíz, con el entorno virtual activo
npm --prefix frontend run build
cd backend
python manage.py collectstatic --noinput
python manage.py runserver 127.0.0.1:8000
```

Abre `http://127.0.0.1:8000/dashboard/` e inicia sesión. Si compilaste después de arrancar Django, reinicia el servidor para que detecte `frontend/dist/`. `npm run preview` es solo una previsualización de archivos estáticos y no incorpora el proxy de desarrollo ni sustituye al flujo integrado.

## API

Autenticación por **cookie de sesión Django**. El acceso a los datos requiere el rol ADMIN de SAP o el grupo `Marketplace Agent`. Las respuestas paginadas incluyen `count`, `next`, `previous` y `results`. Vendedores, observaciones e historial de asignaciones devuelven 50 registros por página. Planes y responsables devuelven 20.

| Endpoint | Métodos | Comportamiento |
| --- | --- | --- |
| `/api/` | GET | Índice de endpoints, con rol autorizado |
| `/api/sellers/` | GET, POST | Lista accesible; búsqueda `search`, filtro `active_plans=1/0`, paginación y número de planes abiertos; el alta requiere administración |
| `/api/sellers/{id}/` | GET, PUT, PATCH, DELETE | Consulta de vendedores accesibles y escritura reservada a ADMIN |
| `/api/metrics/` | GET | Observaciones accesibles; filtros `seller` y `latest=1`, con clasificación del backend |
| `/api/metrics/{id}/` | GET | Detalle de observación accesible |
| `/api/workspace/` | GET | Sesión, capacidades y token CSRF |
| `/api/profile/` | PATCH | Nombre, apellidos y usuario de la sesión |
| `/api/profile/photo/` | GET, POST, DELETE | Consultar, subir, sustituir o eliminar la foto propia |
| `/api/profile/password/` | POST | Cambio de contraseña con verificación de la actual |
| `/api/users/`, `/api/users/{id}/` | GET, POST / PATCH | Directorio, alta, edición y estado de las cuentas por ADMIN |
| `/api/assignments/`, `/api/assignments/{id}/` | PATCH | Asignación individual o por lote con comprobación del responsable anterior por ADMIN |
| `/api/assignments/{id}/history/` | GET | Historial de asignación paginado por ADMIN |
| `/api/onboarding/complete/` | POST | Guarda la finalización u omisión de la guía del usuario actual |
| `/api/overview/` | GET | Resumen operativo, prioridades y revisiones |
| `/api/responsibles/` | GET | Responsables autorizados, búsqueda y paginación |
| `/api/plans/` | GET, POST | Lista paginada y creación atómica con varios indicadores |
| `/api/plans/{id}/` | GET, PATCH | Detalle, evaluación y edición autorizada |
| `/api/plans/{id}/actions/` | POST | Crear una acción |
| `/api/plans/{id}/actions/{action_id}/` | PATCH | Editar acción, estado, finalización y evidencias |
| `/api/plans/{id}/metrics/` | POST | Añadir un indicador a un plan abierto |
| `/api/plans/{id}/metrics/{metric_id}/` | PATCH | Editar el objetivo mientras el dominio lo permita |
| `/api/plans/{id}/reviews/` | POST | Registrar una revisión histórica |
| `/api/plans/{id}/close/` | POST | Finalización con razones, permiso específico y `confirm: true` |
| `/accounts/login/` | GET, POST | Formulario HTML y creación de sesión; POST con CSRF |
| `/accounts/logout/` | POST | Cierre de sesión con CSRF |
| `/healthz/` | GET, HEAD | Disponibilidad SQL; 200 o 503 sin datos privados |

POST de vendedor, con sesión administrativa y token CSRF válidos:

```json
{"name": "Tienda Ficticia", "reference": "FICTICIA-003"}
```

Las escrituras autenticadas necesitan `X-CSRFToken` o el campo de formulario `csrfmiddlewaretoken`. Las políticas y las observaciones iniciales siguen registrándose por un superusuario. La Fase 2 añade la API de planes, acciones, objetivos y revisiones con los permisos existentes y aislamiento por vendedor. La autoría la impone el servidor; las revisiones y los planes finalizados conservan su histórico.

Para editar planes, objetivos y acciones o cerrar un plan, React envía la `revision` recibida: una revisión obsoleta devuelve `409` y requiere recargar. Los clientes anteriores sin revisión conservan escrituras serializadas, pero no detectan formularios obsoletos. En POST de planes/acciones, `Idempotency-Key` (UUID) permite repetir los mismos datos: devuelve el plan existente y no crea otro registro; reutilizar la clave con datos distintos da `409`. Sin clave, cada POST es una nueva creación. Las revisiones se deduplican por objetivo y periodo.

Clasificaciones: `ok`, `alarm`, `suspension_threshold`, `insufficient_orders`, `not_evaluable` y `below_reference`. MQC exige una ventana mensual y volumen conocido suficiente; el detalle de la convención de periodos está en [dominio](docs/dominio.md). `suspension_threshold` significa exclusivamente que la observación alcanza el umbral informativo: SAP no ejecuta suspensiones. Sin sesión o rol se devuelve `403`; un recurso ajeno se oculta con `404`; errores de validación producen `400`; métodos no implementados, `405`.

## Usuarios y permisos

| Rol | Capacidades actuales |
| --- | --- |
| Administrador SAP (`ADMIN`) | Acceso global a cuentas, asignaciones, vendedores, indicadores y planes desde React |
| Superusuario Django | Rol ADMIN en SAP y acceso adicional al sitio Django Admin |
| Marketplace Agent (incluye uso por Account Manager) | Consulta de vendedores e indicadores asignados y gestión de sus planes con los permisos Django correspondientes |
| Autenticado sin rol | Sin acceso a la API de dominio; portal sin vendedores |
| Anónimo | Formulario de acceso; sin acceso a datos |

El filtrado del queryset se aplica tanto al listado como al detalle y a las escrituras. No se confía en ocultar botones para autorizar. Conceder `is_staff` por sí solo no otorga acceso a planes: se exige también grupo y permisos Django. El superusuario mantiene acceso al catálogo de indicadores y políticas en Django Admin.

### Despliegue de la actualización multiusuario

Compila React con `npm run build` y prepara la versión de Django correspondiente. En el paso de release de la base de destino, ejecuta `python backend/manage.py migrate --plan` y `python backend/manage.py migrate --noinput` antes de servir la nueva versión. Para Neon se puede usar el comando existente `npm run db:migrate -- --noinput`.

La migración `sellers.0002_workspace_accounts` actualiza la fila de `evaluador` a `admin` y le asigna el perfil ADMIN de SAP. Conserva la clave primaria y el hash de Django. Si ambas identidades existen, la transacción se detiene para resolver la colisión. Si falta `evaluador`, se instala el esquema sin crear cuentas. Conserva una copia recuperable previa para revertir la migración de identidad.

La migración `sellers.0003_seller_assignment_history` añade el historial de asignación y los controles de sesión de los usuarios nuevos. Cada vendedor admite un único responsable y puede quedar sin asignar. Una transferencia da acceso al nuevo responsable a los indicadores y planes existentes, conservando la autoría y el historial de cada plan.

Tras el release, comprueba con las cuentas existentes que `admin` acepta la contraseña anterior y que el agente conserva sus tiendas y planes. El recorrido automatizado local con base temporal se ejecuta con `python3 scripts/verify_workspace.py` tras compilar React.

Casos de uso disponibles:

| Actor | Caso de uso | Resultado |
| --- | --- | --- |
| Usuario | Iniciar sesión y abrir el portal Django | Consulta únicamente los vendedores permitidos por su rol |
| Agente | Editar una tienda asignada mediante API | Datos de la tienda persistidos |
| Administrador | Registrar indicadores y políticas desde Admin | Observaciones vinculadas al vendedor, canal, periodo y versión |
| Agente | Abrir las secciones React | Consulta de vendedores e indicadores reales con clasificación informativa |

El agente habilitado puede crear planes propios, añadir objetivos y acciones, registrar revisiones y finalizar el plan documentando el resultado. El cierre exige un permiso específico; el histórico no se edita ni se elimina desde Admin. [Recorrido completo y decisiones](docs/fase-1.md).

## Seguridad

Sesiones persistidas, CSRF en login/logout y escrituras, permisos por vendedor y operación, ORM y escape de HTML, FK protegidas, histórico conservado por las rutas soportadas y transacciones. React valida los formularios y Django vuelve a validar cada escritura. La Fase 3 añade bloqueo persistente de login (cinco fallos, quince minutos), revisiones para detectar ediciones obsoletas y claves idempotentes para crear planes/acciones sin duplicarlos al reintentar. El acceso SQL privilegiado puede eludir controles de aplicación; no se afirma inmutabilidad criptográfica.

Con `DEBUG=False` se exige clave privada, hosts exactos y PostgreSQL con TLS; se activan cookies Secure, HSTS, redirección HTTPS y protección de iframes. No se permite `sslmode=disable`. `/healthz/` sólo informa de disponibilidad SQL y admite el probe HTTP interno. `check --deploy` no silencia avisos Django; se justifica exclusivamente `axes.W006` porque el bloqueo global por usuario no depende de IP, cookies o User-Agent. Véanse pruebas y explicación en [Fase 3](docs/fase-3.md).

HTTPS/proxy, permisos, CSRF, persistencia tras redesplegar y recuperación de una copia real de Neon se verificaron según el [acta](docs/verificacion-publica.md). La copia se restauró únicamente en PostgreSQL 18 aislado; no se acredita un backup programado ni PITR ilimitado. Render queda como antecedente, sin contratación. La segunda red independiente y la continuidad durante evaluación siguen pendientes.

## Testing

Ejecuta los tests Django **desde `backend/`** para que el descubrimiento incluya las tres aplicaciones:

```bash
# Entorno virtual activo; desde la raíz
python -m pip check
cd backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test --verbosity 2
cd ../frontend
npm test
npm run build
cd ..
python scripts/check_production.py
```

La Fase 3 conserva las pruebas anteriores y añade regresiones de reintentos, ediciones obsoletas, seguridad y volumen, además de pruebas `TransactionTestCase` con conexiones PostgreSQL independientes. SQLite omite expresamente las pruebas de bloqueo: no acredita concurrencia de filas. Los resultados exactos están en [fase-3.md](docs/fase-3.md).

```bash
# QA opcional; Python con Playwright/Chromium y binarios PostgreSQL disponibles:
python3 scripts/verify_phase3.py --pg-bin /usr/lib/postgresql/14/bin
```

El script crea un PostgreSQL aislado y temporal, aplica migraciones, ejecuta tests, arranca Gunicorn con `DEBUG=False` y TLS de prueba, verifica Chromium, reinicios y una restauración separada. Nunca usa la base ni las cuentas locales del usuario. Escribe evidencias en `artifacts/phase3/`, ignorado por Git. No es un despliegue público. Playwright y las herramientas de auditoría no son dependencias de la aplicación.

`check_production.py` sigue siendo sólo una comprobación estática con valores ficticios. GitHub Actions incluye PostgreSQL 16, pruebas SQLite y la verificación del paquete Vercel. El candidato público **`97b4bff55a07b8fd3c71b05740748db5bf63438b`** tiene [CI aprobada de su SHA exacto](https://github.com/Pablorossl/Seller-Action-Plan-SAP-/actions/runs/41722300443). Neon usa PostgreSQL 18, comprobado además mediante aceptación pública y restauración aislada. La [Fase 2](docs/fase-2.md) conserva sus evidencias históricas.

## Despliegue

**Configuración Neon del 03/11/2026:** proyecto `empty-feather-02803695`, rama `production`, verificados con CLI autenticado. `neon deploy` descargó las variables a `.env`; las 33 migraciones están aplicadas. Build, login, React, API y persistencia de datos y sesiones tras reiniciar Django comprobados contra PostgreSQL real con TLS. Evidencias e incidencias resueltas en [Neon setup](docs/neon-setup.md). `npm run build` compila React, `npm start` inicia Django localmente y `npm run verify:neon -- --allow-writes` repite la prueba funcional con registros temporales.

**Destino actual: Vercel Hobby + Neon Free**, para una demo personal no comercial de bajo tráfico. Preset Django, raíz `backend`, build `python build_vercel.py` e inclusión de fuentes externas a la raíz. React se empaqueta dentro del backend y Vercel sirve los estáticos por CDN; Django mantiene login, sesiones, dashboard y API en el mismo origen. PostgreSQL externo con TLS conserva los datos; SQLite sigue disponible localmente.

**Aplicación pública:** [https://sap-bice.vercel.app](https://sap-bice.vercel.app). El 03/11/2026 se corrigió la conexión Git al repositorio ID `1430152684`, se configuró Production y se publicó el candidato aprobado en el deployment `dpl_DVtuHFEv9eTba7V8ShdLASR9BBTi`. Vercel sigue en Hobby y Neon en Free, sin contratación ni medios de pago añadidos. Se verificaron login, React, API, flujo completo, rectificaciones, aislamiento, CSRF, persistencia tras redesplegar el mismo SHA y recuperación en PostgreSQL 18 aislado. El [acta pública](docs/verificacion-publica.md) y las [evidencias sin secretos](docs/evidencias-publicacion-2026-11-03.json) delimitan lo probado y los pendientes. La [revisión anterior](docs/preparacion-publicacion-vercel-2026-11-03.md) conserva el diagnóstico previo; la [guía](docs/despliegue-vercel.md) explica la operación. Las credenciales ficticias se entregan por canal privado, nunca en el repositorio.

**Acceso a producción:** el formulario utiliza el **nombre de usuario de SAP** y su contraseña. Tener un correo o una cuenta del proveedor de hosting no crea un usuario de la aplicación. Las cuentas de desarrollo de SQLite tampoco se transfieren a Neon al desplegar. Utiliza la cuenta de evaluación entregada por canal privado; si necesitas otra cuenta, su alta debe autorizarse y realizarse explícitamente. No se crean usuarios ni se cambian contraseñas al compilar. Consulta el [diagnóstico del acceso del 04/11/2026](docs/auditoria-login-2026-11-04.md).

Verificación del build y paquete sin publicar: `python scripts/verify_vercel.py` desde el venv con Node 22. No requiere credenciales ni una base real. Las migraciones y la demo nunca se ejecutan durante el build o al importar WSGI. `render.yaml` y [la receta Render](docs/despliegue.md) se conservan como antecedentes de pago; no se aplican para este destino.

## Roadmap

1. **Base técnica:** vendedores, indicadores, roles, React y tests, implementada.
2. **Fase 1:** planes, acciones, objetivos, revisiones y cierre documentado desde Admin, implementada y probada.
3. **Fase 2:** dashboard, vendedores y gestión React de planes, implementados; pruebas y capturas en [fase-2.md](docs/fase-2.md).
4. **Fase 3:** preparación y verificación local de producción, conservada como antecedente.
5. **Publicación:** candidato `97b4bff` con CI aprobada, aceptación pública, persistencia y restauración aislada; ampliación de filtros/paginación documentada.
6. **Entrega académica:** memoria Markdown/PDF/Word, capturas, diagramas, guion de 4:20 y defensa preparados; vídeo real, segunda red y procedimiento personal pendientes.

El [roadmap detallado](docs/hoja-de-ruta.md) define criterios de aceptación. No se prevén integraciones Mirakl en esta fase.

## Demo y documentación académica

**Aplicación pública validada: [sap-bice.vercel.app](https://sap-bice.vercel.app).** Las cuentas ficticias del tribunal se comparten por canal privado. La demo local se abre en `http://127.0.0.1:8000/dashboard/` tras preparar un entorno local separado; no repetir migraciones ni semillas de la instalación en Production. Procedimiento en [despliegue Vercel](docs/despliegue-vercel.md). Nunca publicar contraseñas de evaluación en GitHub.

| Material | Ubicación |
| --- | --- |
| Índice de entrega y pendientes | [Entrega académica](docs/entrega-academica-final-2026-11-03.md) · [Fase 4 histórica](docs/fase-4.md) |
| Memoria técnica | [PDF, 24 páginas revisadas](docs/memoria-pfm.pdf) · [Word](docs/memoria-pfm.docx) · [Markdown](docs/memoria-pfm.md) · [Conversión](docs/exportacion-memoria.md) |
| Capturas, diagramas y pruebas | [Índice visual](docs/evidencias-visuales.md) · [Publicación](docs/evidencias-publicacion-2026-11-03.json) · [Filtros y paginación](docs/evidencias-filtros-paginacion-2026-11-03.json) |
| Vídeo, todavía sin grabar | [Guion de 4:20](docs/guion-video-pfm.md) |
| Defensa | [Exposición y 26 preguntas](docs/preparacion-defensa.md) |
| Requisitos oficiales | [Matriz](docs/trazabilidad-requisitos.md) · [Fuentes](docs/fuentes-pfm.md) |
| Cierre externo | [Acta pública ejecutada](docs/verificacion-publica.md) · [Checklist de entrega](docs/checklist-entrega.md) |

El caso 6% → 4,5% → 3% utiliza datos ficticios y demuestra software, no resultados empresariales. La URL de aplicación ya está validada; faltan vídeo real accesible, revisión personal y trámite académico. La revisión documental actual sigue local y no sustituye el SHA desplegado.

## Cumplimiento académico

| Requisito | Estado actual |
| --- | --- |
| Backend Django | Base y módulo de planes funcionales |
| Modelos, vistas, plantillas, autenticación y persistencia Django | Cumplido para vendedores, indicadores y planes |
| React en una o dos vistas con datos reales | Dashboard, vendedores y planes integrados con datos y escrituras reales de Django |
| Flujo funcional de datos | Caso completo 6% → 4,5% → 3% comprobado en API y navegador, con acciones, revisiones y cierre sin entrar en Admin |
| GitHub, README e historial significativo | Código desplegado `97b4bff` con CI aprobada; evidencias posteriores `575c6c9`; revisión académica actual todavía local |
| URL pública funcional | Verificada en `https://sap-bice.vercel.app` |
| Seguridad y protección de datos | CI, QA y aceptación pública, con límites explícitos en acta |
| Arquitectura coherente | Cumplido para la base técnica |
| Documentación del problema, aportación, usuarios y seguridad | Memoria actualizada con evidencia pública y beneficios esperados separados de lo medido |
| Memoria PDF/Word | [PDF revisado](docs/memoria-pfm.pdf), [Word](docs/memoria-pfm.docx) y [Markdown](docs/memoria-pfm.md) |
| Vídeo ≤5 min | Grabación y enlace pendientes; [guion 4:20](docs/guion-video-pfm.md) preparado |
| Actividades obligatorias aprobadas y autorización docente | Declaración previa del autor; justificantes no inspeccionados, contrastar antes de entregar |

La [matriz de requisitos](docs/trazabilidad-requisitos.md) vincula cada punto con evidencias y la rúbrica. No se puede garantizar una nota por instalar paquetes o aprobar estas pruebas. El README no sustituye a memoria, vídeo ni despliegue.

## Referencias

- [Guía oficial del PFM](https://docs.google.com/document/d/1KhmvNgC4g9WI8suPOBjGFcUCQeA8rVPkoVS53fYLOkQ/edit), releída íntegramente el 03/11/2026. [Registro de fuentes y requisitos](docs/fuentes-pfm.md); no se redistribuye la guía académica en GitHub.
- [PcComponentes: criterios de calidad automatizados](https://marketplacehelp.pccomponentes.com/hc/es-es/articles/20561228339357-criterios-de-calidad-automatizados).
- [PcComponentes: preparación de planes de acción](https://marketplacehelp.pccomponentes.com/hc/es-es/articles/38119386983965-como-mejorar-tus-indicadores-de-calidad-y-preparar-un-plan-de-accion).
- [PcComponentes: NPS y eficiencia de entrega](https://marketplacehelp.pccomponentes.com/hc/es-es/articles/37487009483805-NPS-y-eficiencia-de-entrega).
- [Compatibilidad Django 5.2](https://docs.djangoproject.com/en/5.2/faq/install/) y [checklist de despliegue](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).
- [Django REST Framework](https://www.django-rest-framework.org/), [React con herramientas de compilación](https://react.dev/learn/build-a-react-app-from-scratch), [Vite](https://vite.dev/guide/), [django-environ](https://django-environ.readthedocs.io/en/latest/quickstart.html), [psycopg](https://www.psycopg.org/psycopg3/docs/basic/install.html) y [WhiteNoise](https://whitenoise.readthedocs.io/en/stable/django.html).

Fuentes funcionales y condiciones Render contrastadas el 28/10/2026, sin modificar umbrales ni acceder a datos corporativos. Las referencias técnicas históricas se conservan como documentación de las decisiones.

## Autoría y licencia

Autoría indicada en la licencia preexistente: **Pablo Rosales**. Repositorio con licencia [MIT](LICENSE), conservada sin cambios. Proyecto académico independiente; las marcas citadas pertenecen a sus titulares y no implican afiliación ni respaldo.


## Mi perfil

Pulsa la zona de tu cuenta en el menú lateral o abre `/dashboard/#/profile`. Agentes y administradores pueden guardar o cancelar cada sección por separado. Tras cambiar el nombre de usuario, utiliza el nuevo identificador en el siguiente acceso. El correo y el rol se muestran en modo lectura.

### Contrato y seguridad

- `GET /api/workspace/` proporciona los datos de sesión, incluidos `first_name`, `last_name`, `username`, `email`, `role`, `has_photo` y el token CSRF. React actualiza el estado compartido al guardar. El menú usa la foto privada o las iniciales.
- `PATCH /api/profile/` admite únicamente `first_name`, `last_name` y `username`. El serializador valida los campos y guarda solo las columnas solicitadas. La restricción única de Django resuelve también dos cambios simultáneos al mismo usuario. Los errores de validación devuelven HTTP 400 con mensajes por campo.
- `POST /api/profile/photo/` recibe el archivo multipart `photo`. El navegador permite previsualizar y cancelar. Para dejar margen en el proxy, reduce a JPEG de hasta 768 px los archivos de más de 4 MiB y hasta 5 MiB. Django limita la entrada a 5 MiB y 16 megapíxeles. Pillow decodifica JPEG, PNG y WebP estáticos, corrige la orientación y genera un JPEG de hasta 384 × 384 sin metadatos. La sustitución ocurre tras validar. `GET` devuelve el JPEG privado o 404. `DELETE` recupera las iniciales.
- `POST /api/profile/password/` recibe `old_password`, `new_password1` y `new_password2`. La estimación visual de fortaleza es orientativa. El formulario compartido con Django comprueba la clave actual, la coincidencia, el cambio efectivo y los validadores configurados. Se bloquea la fila durante la actualización, se guarda el hash de Django y se rota la clave de sesión con `update_session_auth_hash`. Las demás sesiones pierden validez al volver a usarlas. El éxito devuelve 204.
- Las operaciones usan la sesión autenticada y el usuario que Django obtiene de ella. Los endpoints carecen de identificador de destino y rechazan campos ajenos a la operación. Las escrituras del cliente envían `X-CSRFToken`. React escapa el texto al renderizarlo. Las respuestas privadas llevan directivas contra el almacenamiento en caché. Se conserva el cambio inicial obligatorio y la configuración HTTPS de producción.

### Instalación y verificación

Instala las dependencias de `backend/requirements.txt`, ejecuta `python backend/manage.py migrate` y compila con `npm --prefix frontend run build`. La migración `sellers.0004_profilephoto` añade una tabla opcional con clave primaria vinculada al usuario y borrado en cascada. El almacenamiento binario de miniaturas en SQLite o PostgreSQL permite sustituir y borrar en una transacción y evita depender del disco efímero de Vercel. Incluye las imágenes en las copias de la base de datos. El coste de espacio crece con el número de usuarios.

Desde `backend/`, ejecuta `python manage.py test sellers.test_profile`. Para verificar el despliegue, comprueba con una cuenta de prueba por HTTPS el acceso desde el menú, el rechazo de un usuario duplicado, la previsualización y cancelación, la sustitución y eliminación de foto, la continuidad de la sesión actual tras cambiar la clave y el nuevo acceso en otro navegador. Verifica la persistencia tras un redespliegue.
