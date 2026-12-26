# ReumaNutri (`programatesis`)

Sistema experto multiplataforma de soporte nutricional clínico pediátrico para pacientes con enfermedades reumáticas.

## Arquitectura

- **Backend (`backend/`)**: API REST en **FastAPI** (Python 3.11+) con arquitectura por capas / hexagonal pragmática (`api` → `aplicacion` → `domain` → `infraestructura`), pool de conexiones `psycopg_pool`, autenticación JWT verificada contra Supabase Auth y serialización `ORJSONResponse`.
  - La capa `backend/app/domain/` se mantiene libre de acoplamiento a frameworks externos.
  - Endpoints organizados por rol en `backend/app/api/v1/endpoints/roles/` (`admin`, `medico`, `nutricionista`, `nutricionista_admin`, `crud_nutricion`, `tutor`, `perfil` y `compatibilidad`).
- **Frontend (`frontend/flutter_app/`)**: Aplicación **Flutter** (Dart `>=3.3.0`) con gestión de estado **Riverpod**, **Dio** y **Supabase Flutter (PKCE + Realtime)**:
  - **Web clínica/administrativa:** `lib/main_web.dart` (roles `admin`, `medico`, `nutricionista`).
  - **App móvil Tutor:** `lib/main_tutor_mobile.dart` (rol `tutor`, Android/iOS).
- **Base de datos y funciones (`supabase/`)**: **PostgreSQL** en Supabase (esquemas `usuarios`, `clinico`, `nutricion`, `interaccion`, `heuristico`, `referencia`, `seguridad`), migraciones SQL versionadas en `supabase/sql/` y 3 Edge Functions en `supabase/functions/`.

## Estructura principal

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
│   ├── .env.example              # Plantilla de variables de entorno
│   └── requirements.txt
├── frontend/flutter_app/
│   ├── lib/
│   │   ├── core/                 # Config, red (Dio), providers, servicios y tema
│   │   ├── features/             # Módulos por rol (admin, auth, medico, nutricionista, perfil, tutor)
│   │   └── shared/               # Modelos y widgets reutilizables
│   ├── test/                     # Pruebas unitarias Flutter
│   ├── run_web.bat               # Acceso rápido web local
│   └── run_movil.bat             # Acceso rápido móvil local
├── supabase/
│   ├── functions/                # Edge Functions (autenticadas vía auth.getUser)
│   └── sql/                      # Migraciones SQL y endurecimiento RLS (HU01–HU16)
├── debug/                        # Scripts PowerShell de arranque y material de referencia OMS
└── docs/                         # Arquitectura, base de datos, reglas clínicas y política de privacidad
```

## Requisitos previos

- Python 3.11+
- Flutter SDK (`>=3.3.0 <4.0.0`)
- Google Chrome (para ejecución web)
- Proyecto Supabase configurado y variables en `backend/.env` (ver `backend/.env.example`)

## Arranque rápido

### Opción automática (PowerShell desde la raíz)

```powershell
# Web (admin, médico, nutricionista) — levanta backend + Chrome
.\debug\start_web.ps1

# Modo rápido en profile (sin hot reload)
.\debug\start_web.ps1 -Fast

# App móvil Tutor (detecta dispositivo y configura adb reverse)
.\debug\start_tutor_mobile.ps1
```

### Opción manual

1. **Backend:**
   ```powershell
   cd backend
   copy .env.example .env   # Completar valores reales
   pip install -r requirements.txt
   python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
   Verificación: `http://127.0.0.1:8000/health` · Swagger: `http://127.0.0.1:8000/docs`.

2. **Frontend Web:**
   ```powershell
   cd frontend/flutter_app
   flutter pub get
   flutter run -d chrome --web-port 3000 -t lib/main_web.dart --dart-define=FASTAPI_BASE_URL=http://127.0.0.1:8000/api/v1
   ```

3. **Frontend Móvil (Tutor):**
   ```powershell
   cd frontend/flutter_app
   flutter devices
   flutter run -d <DEVICE_ID> -t lib/main_tutor_mobile.dart --dart-define=FASTAPI_BASE_URL=http://<IP_LOCAL>:8000/api/v1
   ```

*(Opcional: añadir `--dart-define=SUPABASE_URL=... --dart-define=SUPABASE_ANON_KEY=...` para apuntar a otro entorno.)*

## Pruebas y verificación de calidad

```powershell
# Backend
cd backend
python -m compileall -q app
python -m unittest discover -s tests -v

# Frontend
cd frontend/flutter_app
flutter analyze
flutter test
```

## Seguridad y despliegue

- **Backend:** desplegado en **Railway** (`backend/railway.json` / `backend/Procfile`).
- **Web:** desplegada en **Cloudflare Pages** (`https://nutrireuma-web1.pages.dev`).
- **Móvil:** Android (`com.nutrireuma.app`) con verificación App Links en `/.well-known/assetlinks.json`.
- **Controles de seguridad activos:** validación JWT fail-closed (sin aceptar claims sin firma), roles autoritativos desde BD (ignora `user_metadata`), whitelist estricta de catálogos `(esquema, tabla)`, DTO estricto en `PUT /perfil/mi-perfil`, validación IDOR en rutas `/tutor/*` y planes, validación de ventana horaria de consumo con hora del servidor (`America/Guayaquil`) y `Cache-Control: no-store` en rutas de usuarios/perfil.
- **Acciones en Supabase Dashboard:**
  1. Ejecutar [supabase/sql/hu16_rls_audit_and_hardening.sql](supabase/sql/hu16_rls_audit_and_hardening.sql) en SQL Editor para auditar y activar RLS en las tablas clínicas, de pacientes e interacción.
  2. Redesplegar Edge Functions:
     ```powershell
     supabase functions deploy plan-inteligente recomendacion-puntual reemplazo-equivalente
     ```
     *(Nota: `plan-inteligente` y `recomendacion-puntual` devuelven `410 Gone` por seguridad clínica porque no filtran alergias ni reglas reumáticas; la planificación segura vive en FastAPI.)*

## Documentación adicional

- [Arquitectura completa](docs/ArquitecturaFull.md)
- [Arquitectura y diagrama UML](docs/ARQUITECTURA_Y_DIAGRAMA_UML.md)
- [Base de datos completa](docs/BaseDatosFull.md)
- [Reglas del recomendador](docs/reglas_recomendador.md)
- [Guía detallada de arranque](debug/docs/arranque_app.md)
