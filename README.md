<div align="center">

<img src="./docs/banner.svg" alt="NutriReuma Banner" width="100%" />

<br>

<a href="#arquitectura-del-sistema"><img src="https://img.shields.io/badge/Arquitectura-Hexagonal-0F172A?style=for-the-badge" alt="Arquitectura"></a>
<a href="#roles-y-experiencias"><img src="https://img.shields.io/badge/Roles-4_Perfiles-2DD4BF?style=for-the-badge&labelColor=0F172A" alt="Roles"></a>
<a href="#arranque-rápido"><img src="https://img.shields.io/badge/Arranque-Rápido-FB923C?style=for-the-badge&labelColor=0F172A" alt="Arranque"></a>
<a href="#seguridad-y-control-clínico"><img src="https://img.shields.io/badge/Seguridad-RLS_+_JWT-10B981?style=for-the-badge&labelColor=0F172A" alt="Seguridad"></a>
<br>

<img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/FastAPI-ORJSON-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
<img src="https://img.shields.io/badge/Flutter-Dart_3.3+-02569B?style=flat-square&logo=flutter&logoColor=white" alt="Flutter">
<img src="https://img.shields.io/badge/Supabase-PostgreSQL-3ECF8E?style=flat-square&logo=supabase&logoColor=white" alt="Supabase">
<img src="https://img.shields.io/badge/CI-GitHub_Actions-2088FF?style=flat-square&logo=github-actions&logoColor=white" alt="CI">

<br>

[Qué es](#qué-es-nutrireuma) •
[Roles](#roles-y-experiencias) •
[Arquitectura](#arquitectura-del-sistema) •
[Pipeline Clínico](#pipeline-clínico-y-esquemas) •
[Arranque](#arranque-rápido) •
[Seguridad](#seguridad-y-control-clínico) •
[Docs](#documentación-adicional)

</div>
<p align="center">
  <img src="./programa.gif" alt="Flujo de arquitectura de NutriReuma" width="100%" />
</p>

---

## ¿Qué es NutriReuma?

**NutriReuma (`programatesis`)** es un sistema experto multiplataforma de soporte nutricional clínico pediátrico para pacientes con enfermedades reumáticas. Integra **estándares antropométricos de la OMS**, **reglas heurísticas de exclusión clínica** (alergias, interacciones y restricciones reumáticas) y **seguimiento diario en tiempo real** entre el equipo multidisciplinario y el tutor del paciente.

```text
[Evaluación OMS] ──▶ [Motor Heurístico FastAPI] ──▶ [Plan Validado] ──▶ [Seguimiento Tutor + Realtime]
                          │
                          ├─ Exclusión de alergias y restricciones reumáticas
                          ├─ Reemplazos equivalentes auditados
                          └─ Ventana horaria validada en servidor (America/Guayaquil)
```

| Pilar | Qué resuelve | Implementación |
| :--- | :--- | :--- |
| **Motor Clínico Seguro** | Evita planes genéricos o contraindicados en pediatría reumatológica. | Reglas puras en `backend/app/domain/` y `410 Gone` en rutas Edge inseguras. |
| **Doble Experiencia Flutter** | Unifica la gestión clínica web y la adherencia diaria móvil. | `lib/main_web.dart` (Web) y `lib/main_tutor_mobile.dart` (Android/iOS). |
| **Defensa en Profundidad** | Mitiga suplantación, IDOR y exposición de datos clínicos. | JWT *fail-closed*, roles desde BD, DTO estricto y RLS (`HU01–HU16`). |

---

## Roles y Experiencias

| Rol | Plataforma | Entrypoint | Alcance operativo |
| :--- | :--- | :--- | :--- |
| **Administrador** | Web (`Chrome`) | `lib/main_web.dart` | Usuarios, catálogos maestros *(whitelist estricta)*, gobernanza y auditoría. |
| **Médico** | Web (`Chrome`) | `lib/main_web.dart` | Historial clínico, evolución reumática y supervisión interdisciplinaria. |
| **Nutricionista** | Web (`Chrome`) | `lib/main_web.dart` | Tamizaje OMS, creación/edición de planes y reemplazos equivalentes seguros. |
| **Tutor** | Móvil (`Android/iOS`) | `lib/main_tutor_mobile.dart` | Consulta del plan diario, registro de consumos en ventana horaria y alertas. |

---

## Arquitectura del Sistema

<p align="center">
  <img src="./docs/arquitectura.svg" alt="Arquitectura Hexagonal NutriReuma" width="100%" />
</p>

### Secuencia de una recomendación segura

```mermaid
sequenceDiagram
    autonumber
    actor T as Tutor o Nutricionista
    participant F as Flutter Dio
    participant B as FastAPI API
    participant A as Supabase Auth
    participant P as PostgreSQL RLS

    T->>F: Solicita plan o reemplazo
    F->>B: Solicitud REST con Bearer JWT
    B->>A: Verifica firma del token fail-closed
    A-->>B: Token valido y sub
    B->>P: Consulta rol y valida IDOR
    P-->>B: Permisos confirmados
    rect rgb(19, 42, 46)
        B->>B: Aplica OMS, alergias y reglas
    end
    B-->>F: Respuesta ORJSONResponse
    F-->>T: Plan seguro y hora America/Guayaquil
```

---

## Pipeline Clínico y Esquemas

<p align="center">
  <img src="./docs/pipeline-clinico.svg" alt="Pipeline Clínico y Esquemas PostgreSQL" width="100%" />
</p>

- **Esquemas PostgreSQL (`supabase/`):** `usuarios`, `clinico`, `nutricion`, `interaccion`, `heuristico`, `referencia`, `seguridad`.
- **Routers por rol (`backend/app/api/v1/endpoints/roles/`):** `admin`, `medico`, `nutricionista`, `nutricionista_admin`, `crud_nutricion`, `tutor`, `perfil` y `compatibilidad`.
- **Edge Functions (`supabase/functions/`):** autenticadas vía `auth.getUser`; `plan-inteligente` y `recomendacion-puntual` responden `410 Gone` por seguridad clínica.

---

## Estructura del Repositorio

```text
programatesis/
├── .github/workflows/ci.yml      # CI: compileall + unittest + flutter analyze + flutter test
├── backend/
│   ├── app/
│   │   ├── api/v1/               # Routers por rol, DTOs, dependencias y caché acotado
│   │   ├── aplicacion/           # Casos de uso (clínica y nutrición)
│   │   ├── core/                 # Configuración, seguridad JWT y onboarding
│   │   ├── domain/               # Modelos, interfaces, excepciones y servicios puros (OMS/reglas)
│   │   └── infraestructura/      # Pool PostgreSQL, repositorios y cliente Supabase
│   ├── tests/                    # Pruebas unitarias (unittest / compatible con pytest)
│   ├── .env.example
│   └── requirements.txt
├── frontend/flutter_app/
│   ├── lib/
│   │   ├── core/                 # Config, red (Dio), providers, servicios y tema
│   │   ├── features/             # Módulos por rol (admin, auth, medico, nutricionista, perfil, tutor)
│   │   └── shared/               # Modelos y widgets reutilizables
│   ├── run_web.bat / run_movil.bat
│   └── test/
├── supabase/
│   ├── functions/                # Edge Functions (auth.getUser)
│   └── sql/                      # Migraciones SQL y endurecimiento RLS (HU01–HU16)
├── debug/                        # Scripts PowerShell de arranque y material OMS
└── docs/                         # Arquitectura, UML, BD, reglas, privacidad y assets/
```

---

## Requisitos Previos

- **Python** `3.11+`
- **Flutter SDK** `>=3.3.0 <4.0.0`
- **Google Chrome** (ejecución web)
- Proyecto **Supabase** configurado y variables en `backend/.env` (ver `backend/.env.example`)

---

## Arranque Rápido

### Opción automática (PowerShell desde la raíz)

```powershell
# Web (admin, médico, nutricionista) — levanta backend + Chrome
.\debug\start_web.ps1

# Modo rápido en profile (sin hot reload)
.\debug\start_web.ps1 -Fast

# App móvil Tutor (detecta dispositivo y configura adb reverse)
.\debug\start_tutor_mobile.ps1
```

<details>
<summary><b>Opción manual paso a paso (Backend, Web y Móvil)</b></summary>

```powershell
# 1. Backend
cd backend
copy .env.example .env
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# Health: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) | Swagger: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

# 2. Frontend Web
cd frontend/flutter_app
flutter pub get
flutter run -d chrome --web-port 3000 -t lib/main_web.dart --dart-define=FASTAPI_BASE_URL=[http://127.0.0.1:8000/api/v1](http://127.0.0.1:8000/api/v1)

# 3. Frontend Móvil (Tutor)
cd frontend/flutter_app
flutter devices
flutter run -d <DEVICE_ID> -t lib/main_tutor_mobile.dart --dart-define=FASTAPI_BASE_URL=http://<IP_LOCAL>:8000/api/v1
```

> Opcional: añadir `--dart-define=SUPABASE_URL=... --dart-define=SUPABASE_ANON_KEY=...` para apuntar a otro entorno.

</details>

---

## Pruebas y Verificación de Calidad

| Capa | Comando | Propósito |
| :--- | :--- | :--- |
| **Backend** | `cd backend && python -m compileall -q app` | Verificación de sintaxis |
| **Backend** | `cd backend && python -m unittest discover -s tests -v` | Pruebas unitarias |
| **Frontend** | `cd frontend/flutter_app && flutter analyze` | Análisis estático Dart |
| **Frontend** | `cd frontend/flutter_app && flutter test` | Pruebas unitarias Flutter |

---

## Seguridad y Control Clínico

| Capa | Control activo | Detalle técnico |
| :--- | :--- | :--- |
| **Autenticación** | JWT *fail-closed* | Rechaza tokens sin firma válida verificada contra Supabase Auth. |
| **Autorización** | Roles autoritativos en BD | Ignora `user_metadata`; validación IDOR en rutas `/tutor/*` y planes. |
| **Entrada & Catálogos** | DTO estricto + *whitelist* | `PUT /perfil/mi-perfil` acotado; catálogos filtrados por `(esquema, tabla)`. |
| **Tiempo & Caché** | Hora servidor + `no-store` | Ventana horaria en `America/Guayaquil`; `Cache-Control: no-store` en perfiles. |

### Despliegue
- **Backend:** **Railway** (`backend/railway.json` / `backend/Procfile`)
- **Web:** **Cloudflare Pages** (`https://nutrireuma-web1.pages.dev`)
- **Móvil:** Android (`com.nutrireuma.app`) con verificación App Links en `/.well-known/assetlinks.json`

<details>
<summary><b>Checklist en Supabase Dashboard</b></summary>

1. Ejecutar [supabase/sql/hu16_rls_audit_and_hardening.sql](supabase/sql/hu16_rls_audit_and_hardening.sql) en SQL Editor para auditar y activar RLS en las tablas clínicas, de pacientes e interacción.
2. Redesplegar Edge Functions:
   ```powershell
   supabase functions deploy plan-inteligente recomendacion-puntual reemplazo-equivalente
   ```
   > Nota: `plan-inteligente` y `recomendacion-puntual` devuelven `410 Gone` por seguridad clínica (no filtran alergias ni reglas reumáticas); la planificación segura vive en FastAPI.

</details>

---

## Documentación Adicional

| Documento | Contenido |
| :--- | :--- |
| [Arquitectura completa](docs/ArquitecturaFull.md) | Diseño técnico completo y decisiones de arquitectura. |
| [Arquitectura y diagrama UML](docs/ARQUITECTURA_Y_DIAGRAMA_UML.md) | Diagramas UML de clases, secuencia y componentes. |
| [Base de datos completa](docs/BaseDatosFull.md) | Esquemas, tablas y relaciones PostgreSQL. |
| [Reglas del recomendador](docs/reglas_recomendador.md) | Motor heurístico, exclusiones clínicas y criterios OMS. |
| [Guía detallada de arranque](debug/docs/arranque_app.md) | Pasos extendidos de configuración local. |
