# Arquitectura Completa — NutriReuma

> **Versión:** 1.1.0 · **Actualizado:** 25/12/2026 · **Dominio:** Soporte nutricional clínico pediátrico en enfermedades reumáticas

[1. Visión General](#1-visión-general-de-la-arquitectura) •
[2. Backend FastAPI](#2-backend--arquitectura-por-capas) •
[3. Frontend Flutter](#3-frontend--arquitectura-flutter) •
[4. Base de Datos](#4-base-de-datos) •
[5. Edge Functions](#5-supabase-edge-functions) •
[6. Flujo de Datos](#6-flujo-de-datos-completo) •
[7. Mapeo API ↔ BD](#7-mapeo-frontend--backend) •
[8. Stack y Versiones](#8-tecnologías-y-versiones) •
[9. Patrones](#9-patrones-de-diseño-implementados) •
[10. Calidad](#10-consideraciones-de-calidad)

---

## 1. Visión General de la Arquitectura

**NutriReuma** es un sistema experto multiplataforma de soporte nutricional para pacientes pediátricos con enfermedades reumáticas. Combina una arquitectura **por capas** en el backend, módulos por rol en el frontend, persistencia relacional en PostgreSQL y controles de seguridad por capas.

- **Backend:** FastAPI (Python 3.11+) con separación `api` → `aplicacion` → `domain` → `infraestructura`.
- **Frontend:** Flutter (Dart `>=3.3.0`) con organización *feature-first* y registro modular por rol.
- **Base de datos:** PostgreSQL 17.6 en Supabase con esquemas segmentados, vistas y políticas RLS.
- **Autenticación:** Supabase Auth con JWT y validación de sesión.
- **Edge Functions:** Deno/TypeScript para funciones serverless autenticadas.

<p align="center">
  <img src="./docs/assets/arquitectura-capas.png" alt="Diagrama de arquitectura por capas de NutriReuma" width="100%" />
</p>

<details>
<summary><b>Mapa ASCII de referencia rápida (Frontend, Backend y Supabase)</b></summary>

```text
┌─────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Flutter)                           │
│  [Admin]  [Médico]  [Nutricionista]  [Tutor]                        │
│     └──────────────┴─────────┴──────────┘                           │
│                         │                                           │
│              Role Shell + Module Registry                           │
│                         │                                           │
│             Riverpod (State Management)                             │
│                         │                                           │
│             Dio API Client + Supabase Client                        │
└─────────────────────────┼───────────────────────────────────────────┘
                          │ HTTP (JSON / Bearer JWT)
                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     BACKEND (FastAPI)                               │
│  • Presentación (api/v1): auth, admin, médico, nutri, tutor, perfil │
│  • Aplicación: casos de uso clínicos y nutricionales               │
│  • Dominio: modelos, servicios (OMS, heurística), puertos, errores  │
│  • Infraestructura: psycopg_pool, repositorios, cliente Supabase    │
└─────────────────────────┼───────────────────────────────────────────┘
                          │ SQL / RLS
                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│              SUPABASE (PostgreSQL + Auth + Edge Functions)          │
│  PostgreSQL (esquemas de negocio/referencia) · Auth · Storage · EF  │
└─────────────────────────────────────────────────────────────────────┘
```

</details>

### 1.1 Paradigmas de Programación

| Paradigma | Backend (Python) | Frontend (Dart/Flutter) |
| :--- | :--- | :--- |
| **Orientado a objetos (POO)** | Herencia en excepciones (`ErrorValidacion(ErrorDominio)`), encapsulamiento en repositorios/servicios | `ConsumerStatefulWidget`, `ConsumerWidget`, composición de widgets |
| **Funcional** | `map()`, `filter()`, comprehensions, `staticmethod`, DTOs inmutables | `maybeWhen()`, `when()` en `AsyncValue`, funciones flecha, `final` |
| **Asíncrono** | `async/await` en casos de uso, `@asynccontextmanager` en lifespan | `FutureBuilder`, `StreamProvider`, `async/await` |
| **Declarativo** | Decoradores FastAPI, Pydantic `BaseSettings` | Árbol de widgets y providers Riverpod |
| **Basado en enumeraciones** | Códigos/estados de dominio y error | `enum AppRole` con extensiones (`AppRoleX`) |
| **Orientado a interfaces** | ABC en `interfaces.py` | Interfaces implícitas en Dart |
| **Por contratos** | Type hints estrictos y validadores Pydantic | Null safety y tipado estático |
| **Reactivo** | No aplica | `StreamProvider`, `StateProvider`, `ref.watch()` |

### 1.2 Estándares de Codificación

#### Backend (Python)

| Estándar | Aplicación |
| :--- | :--- |
| **PEP 8 / 484 / 257 / 20** | `snake_case`, 4 espacios, type hints, docstrings y claridad explícita |
| **Nombres** | `snake_case` (funciones/variables), `PascalCase` (clases), `UPPER_CASE` (constantes) |
| **DRY / KISS** | Reutilización por herencia/composición y funciones acotadas |
| **Imports** | Estándar → terceros → locales |
| **Excepciones** | Jerarquía de dominio con relanzamiento controlado |

```python
class ErrorValidacion(ErrorDominio):
    """Excepción lanzada cuando un modelo de dominio no cumple sus reglas."""


class PerfilPaciente(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_paciente: str
    nombre: str
    fecha_nacimiento: date
    alergias: list[Alergia] = []

    def validar(self) -> None:
        if self.fecha_nacimiento > date.today():
            raise ErrorValidacion("La fecha de nacimiento no puede ser en el futuro")
```

#### Frontend (Dart/Flutter)

| Estándar | Aplicación |
| :--- | :--- |
| **Effective Dart** | `lowerCamelCase`, `PascalCase`, `snake_case` en archivos |
| **Null safety & inmutabilidad** | Uso explícito de `?`, `??` y preferencia por `final` |
| **UI & estado** | Extracción a métodos `_buildX()`, providers top-level y repositorios inyectados |

```dart
final appRoleProvider = FutureProvider<AppRole>((ref) async {
  final session = ref.watch(authSessionProvider).valueOrNull;
  if (session == null) return AppRole.tutor;
  final roleFromApi = await _resolveRoleFromBackend(accessToken: session.accessToken);
  return roleFromApi ?? AppRole.tutor;
});
```

### 1.3 Patrones de Diseño Implementados

| Patrón | Backend | Frontend |
| :--- | :--- | :--- |
| **Arquitectura por capas** | `api` → `aplicacion` → `domain` → `infraestructura` | `core` → `shared` → `features` |
| **Repository** | Puertos en `domain`, adaptadores en `infraestructura` | `SupabaseCrudRepository` |
| **Inyección de dependencias** | `dependencias.py` / `deps.py` | Providers Riverpod (`dioProvider`, etc.) |
| **DTO** | `dtos/` (aislamiento de entrada/salida) | Modelos por *feature* |
| **Strategy & Template** | Servicios de dominio intercambiables y flujos base | Ciclo de widgets reutilizables |
| **Observador / Reactivo** | — | Riverpod + `StreamProvider` |
| **Factory & Singleton** | `get_settings()`, `get_pool()` | `buildApiClient()`, providers |
| **Adapter & Context Manager** | Repositorios y `db_cursor()` | Interceptores Dio |
| **Exception Hierarchy & Registry** | `ErrorDominio` y `route_registry.py` | `role_module_registry.dart` |

---

## 2. Backend — Arquitectura por Capas

### 2.1 Principios de Diseño

- **Independencia del framework:** FastAPI actúa como capa de transporte.
- **Independencia de UI y persistencia:** contratos desacoplados de vistas y motores SQL.
- **Testabilidad:** reglas OMS y heurísticas verificables sin levantar infraestructura externa.

### 2.2 Estructura de Capas

<details>
<summary><b>Árbol de carpetas de <code>backend/app/</code></b></summary>

```text
backend/app/
├── main.py                         # Lifespan, CORS, middlewares y exception handlers
├── core/                           # config.py, security.py (JWT y UserContext)
├── api/
│   ├── deps.py                     # get_current_user, require_roles
│   └── v1/
│       ├── router.py / route_registry.py / dependencias.py
│       ├── dtos/
│       └── endpoints/
│           ├── contexto_autenticacion.py
│           └── roles/              # admin, medico, nutricionista, nutricionista_admin, tutor, perfil, compatibilidad
├── aplicacion/
│   ├── clinica/                    # pacientes, control clínico, catálogos, perfil, usuarios, adherencia
│   └── nutricion/                  # ingredientes, variables, planes, reglas, seguimiento
├── domain/
│   ├── modelos/                    # paciente, usuario, clinico, reglas, seguimiento, plan_nutricional
│   ├── servicios/                  # servicio_oms, planificador, heuristico, restricciones, resolutor_conflictos
│   ├── repositorios/interfaces.py  # Puertos
│   ├── dtos/ & excepciones.py
└── infraestructura/
    ├── database/db.py              # ConnectionPool (psycopg_pool)
    ├── supabase/client.py
    ├── repositorios/               # Implementaciones PostgreSQL
    └── servicios/servicio_oms.py
```

</details>

### 2.3 Flujo de una Solicitud

```text
Cliente Flutter (Bearer JWT)
  └─▶ CORS & Exception Handlers
        └─▶ get_current_user() ──▶ decode_supabase_token() ──▶ build_user_context()
              └─▶ require_roles() (rol desde BD)
                    └─▶ Endpoint ──▶ Use Case ──▶ Domain Service ──▶ Repository (psycopg_pool)
                          └─▶ ORJSONResponse (200 / 400 / 404 / 500 / 503)
```

### 2.4 Endpoints por Rol

| Prefijo / Ruta | Rol | Alcance |
| :--- | :--- | :--- |
| `/api/v1/me`, `/auth-context` | Autenticado | Contexto de sesión |
| `/api/v1/usuarios`, `/roles`, `/tutores` | Admin | Gestión de cuentas y tutores |
| `/api/v1/pacientes`, `/pre-diagnostico-nutricional`, `/reglas-medicas`, `/catalogos` | Médico | Expediente, controles OMS y reglas clínicas |
| `/api/v1/ingredientes`, `/recetas`, `/plan-automatico`, `/plan-manual` | Nutricionista | Catálogo nutricional y planes |
| `/api/v1/nutricionista/*` | Nutricionista Admin | Variables, etiquetas, momentos, tipos de plato y combinaciones |
| `/api/v1/tutor/*` | Tutor | Pacientes asignados, plan diario, preferencias, consumo y compras |
| `/api/v1/perfil/mi-perfil` | Autenticado | Perfil propio (DTO estricto) |
| `/api/v1/planes`, `/recetas-permitidas`, `/crud/*`, `/composicion` | Compatibilidad | Rutas de soporte y catálogos con *whitelist* |

### 2.5 Servicios de Dominio Clave

| Servicio | Responsabilidad |
| :--- | :--- |
| **ServicioOMS** | Cálculo de *z-scores*, selección de indicador antropométrico y clasificación nutricional |
| **ServicioPlanificador** | Generación de planes semanales con ponderación y priorización de recetas potenciadas |
| **ServicioHeuristico** | Cruce de condiciones activas con reglas para bloquear, permitir, recomendar o alertar |
| **RestriccionesAlimentarias** | Mapeo de restricciones dietéticas a etiquetas bloqueantes |
| **ResolutorConflictos** | Desambiguación cuando múltiples reglas afectan un mismo ingrediente |

### 2.6 Seguridad, Autenticación y Excepciones

- **Verificación JWT:** decodificación HS256 con secreto o validación contra Supabase Auth API; sin aceptar *claims* no firmados ante fallos.
- **Contexto de usuario:** validación de cuenta activa y rol autoritativo en BD antes de `assert_allowed_role()`.

| Excepción | HTTP | Uso |
| :--- | :--- | :--- |
| `ErrorValidacion` | `400` | Datos o fechas fuera de rango |
| `ErrorReglaNegocio` | `400` | Infracción clínica o nutricional |
| `ErrorRecursoNoEncontrado` | `404` | Recurso inexistente |
| `Exception` | `500` | Error no controlado (registrado en logs) |

---

## 3. Frontend — Arquitectura Flutter

### 3.1 Principios de Diseño

- **Modularidad por rol:** cada perfil carga solo sus módulos registrados.
- **Estado reactivo:** Riverpod para sesión, perfil, rol y datos por *feature*.
- **Transporte centralizado:** Dio para REST y `supabase_flutter` para Auth/Realtime.

### 3.2 Estructura de Capas

<details>
<summary><b>Árbol de carpetas de <code>frontend/flutter_app/lib/</code></b></summary>

```text
lib/
├── main.dart / main_tutor_mobile.dart / app.dart / bootstrap.dart
├── core/         # config, theme, state (Riverpod), services (realtime, imágenes), session, network (Dio)
├── shared/       # app_role.dart, role_shell.dart, widgets compartidos y escalas
└── features/
    ├── auth/          # login_page.dart, set_password_page.dart
    ├── roles/         # role_module.dart, role_module_registry.dart
    ├── admin/         # catálogos, personal médico, cuentas de tutores
    ├── medico/        # supervisión, controles, condiciones, reglas, OMS
    ├── nutricionista/ # ingredientes, recetas, etiquetas, planes, menú y horarios
    ├── tutor/         # dashboard, calendario, plan diario, consumo, reemplazos, compras, calificación
    ├── shared/        # gestión y expediente compartido
    └── perfil/        # perfil_page.dart
```

</details>

### 3.3 Navegación (`RoleModuleRegistry`) y Comunicación

- En lugar de rutas estáticas tradicionales, `modulesForRole(role)` construye la lista de `RoleModule` (`key`, `title`, `icon`, `builder`) que `RoleShell` monta sobre `IndexedStack`.
- **Dio** consume `/api/v1/` con *timeouts* configurados; **Supabase Flutter** gestiona sesión y suscripciones *Realtime*; las **Edge Functions** cubren consultas puntuales habilitadas.

---

## 4. Base de Datos

### 4.1 Esquemas y Propósito

| Esquema | Tablas / Vistas | Propósito |
| :--- | :--- | :--- |
| `usuarios` | 8 | Usuarios, tutores, pacientes, roles y ubicación |
| `clinico` | 9 + vistas | Diagnósticos, alergias, controles y recomendaciones |
| `nutricion` | 25 | Ingredientes, composición, recetas, etiquetas y momentos |
| `interaccion` | 12 | Planes, ítems, preferencias, evaluaciones y seguimiento |
| `heuristico` | 6 | Condiciones, reglas, acciones y objetivos |
| `referencia` | 6 | Tablas OMS (LMS, *z-scores*, percentiles, clasificaciones) |
| `seguridad` | 2 | Auditoría y registro de errores |
| `public` | 5 | Vistas y recursos compartidos |

### 4.2 Motor Heurístico y Referencias OMS

- **Motor heurístico:** `condicion` ↔ `condicion_regla` → `regla` (acciones: bloquear, permitir, recomendar, sugerir, alertar; restricción de objetivo único por regla).
- **Referencias OMS:** `oms_indicador`, `oms_referencia_zscore` (LMS), `oms_referencia_percentil`, `oms_clasificacion_zscore` y `oms_fuente_archivo`.

---

## 5. Supabase Edge Functions

| Función | Estado | Contrato / Uso |
| :--- | :--- | :--- |
| `reemplazo-equivalente` | Activa (JWT verificado) | Sustitutos de ingrediente desde `nutricion.sustituto_ingrediente` |
| `plan-inteligente` | `410 Gone` | Bloqueada por seguridad clínica; usar `/api/v1/plan-automatico` o `/api/v1/tutor/generar-plan-automatico` |
| `recomendacion-puntual` | `410 Gone` | Bloqueada por seguridad clínica; usar `/api/v1/recetas-permitidas` o `/api/v1/tutor/recetas-seguras/{id_paciente}` |

---

## 6. Flujo de Datos Completo

<p align="center">
  <img src="./docs/assets/secuencia-recomendacion.png" alt="Diagrama de secuencia de recomendación segura" width="100%" />
</p>

1. El tutor abre `plan_diario_page.dart` y solicita generar el plan desde `generar_plan_automatico_modal.dart`.
2. Flutter envía `POST /api/v1/generar-plan-automatico` con `Authorization: Bearer <JWT>`.
3. FastAPI valida identidad y rol, carga condiciones activas del paciente, evalúa reglas heurísticas, filtra recetas seguras y arma el plan semanal.
4. Se persiste el plan y se responde vía `ORJSONResponse` para actualizar `planDiarioProvider`.

---

## 7. Mapeo Frontend ↔ Backend

| Módulo Frontend | Endpoint Backend | Esquema BD |
| :--- | :--- | :--- |
| Admin · Equipo médico / Tutores | `/api/v1/usuarios`, `/api/v1/tutores` | `usuarios.*` |
| Médico · Pacientes / OMS / Reglas | `/api/v1/pacientes`, `/api/v1/pre-diagnostico-nutricional`, `/api/v1/reglas-medicas` | `usuarios.paciente`, `clinico.*`, `heuristico.*`, `referencia.oms_*` |
| Nutricionista · Catálogo y planes | `/api/v1/ingredientes`, `/api/v1/recetas`, `/api/v1/nutricionista/etiquetas`, `/api/v1/plan-manual`, `/api/v1/composicion` | `nutricion.*`, `interaccion.plan_*` |
| Tutor · Seguimiento diario | `/api/v1/tutor/mis-pacientes`, `/api/v1/tutor/plan-diario`, `/api/v1/tutor/consumo`, `/api/v1/tutor/preferencias`, `/api/v1/tutor/lista-compras`, `/api/v1/tutor/evaluar-receta` | `usuarios.tutor_paciente`, `interaccion.*`, `nutricion.receta` |

---

## 8. Tecnologías y Versiones

### 8.1 Backend

- Python `3.11+`, FastAPI `0.115.12`, Uvicorn `0.34.0`, Pydantic `2.11.3`, `psycopg` / `psycopg-pool` `3.2.6`, Supabase SDK `2.15.0`, `python-jose` `3.3.0`, `httpx` `0.28.1`, `orjson` `3.10.16`, `openpyxl` `3.1.5`.

### 8.2 Frontend

- Dart `>=3.3.0`, Flutter `3.x`, `flutter_riverpod` `^2.5.1`, `supabase_flutter` `^2.8.0`, `dio` `5.8.0+1`, `google_fonts` `^6.2.1`, `fl_chart` `^1.2.0`, `intl` `^0.20.0`, `image_picker` `^1.1.2`, `flutter_image_compress` `^2.4.0`.

### 8.3 Base de Datos

- PostgreSQL `17.6` en Supabase.

---

## 9. Patrones de Diseño Implementados

- **Capas y puertos/adaptadores:** `domain` sin acoplamiento a frameworks; repositorios desacoplados en `infraestructura`.
- **Control de entrada y estado:** DTOs estrictos, `RoleModuleRegistry`, Riverpod, `ErrorDominio`, *Strategy*, *Singleton* y `db_cursor()`.

---

## 10. Consideraciones de Calidad

- **Seguridad:** JWT *fail-closed*, roles desde BD (`503` si falla la verificación), anti-IDOR en `/tutor/*`, DTO explícito en `PUT /perfil/mi-perfil`, *whitelist* `(esquema, tabla)`, ventana horaria en `America/Guayaquil`, `Cache-Control: no-store` en perfiles/usuarios y auditoría RLS (`hu16_rls_audit_and_hardening.sql`).
- **Rendimiento:** `psycopg_pool` con reintento acotado en `getconn()`, cachés LRU y en memoria con poda, `ORJSONResponse`, `GZipMiddleware`, índices `pg_trgm` y *timeouts* en Dio (`15s` conexión / `30s` transferencia).
- **Mantenibilidad y CI:** routers segmentados, pruebas en `backend/tests/` y `frontend/flutter_app/test/`, y pipeline `.github/workflows/ci.yml` (`compileall`, `unittest`, `flutter analyze`, `flutter test`) con `logging.exception`.
