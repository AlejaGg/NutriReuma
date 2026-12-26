# ReumaNutri — Frontend Flutter

Aplicación multiplataforma de **ReumaNutri** (web para roles clínicos/administrativos y móvil para tutores).

## Puntos de entrada

- **Web (`admin`, `medico`, `nutricionista`):** `lib/main_web.dart`
- **Móvil (`tutor`):** `lib/main_tutor_mobile.dart`
- **Selector automático por plataforma:** `lib/main.dart`

## Comandos principales

```powershell
# Instalar dependencias
flutter pub get

# Ejecutar Web en Chrome (backend local)
flutter run -d chrome --web-port 3000 -t lib/main_web.dart --dart-define=FASTAPI_BASE_URL=http://127.0.0.1:8000/api/v1

# Ejecutar Móvil Tutor
flutter devices
flutter run -d <DEVICE_ID> -t lib/main_tutor_mobile.dart --dart-define=FASTAPI_BASE_URL=http://<IP_LOCAL>:8000/api/v1

# Análisis estático y pruebas
flutter analyze
flutter test
```

También puedes usar los scripts automáticos desde la raíz del repositorio (`.\debug\start_web.ps1` y `.\debug\start_tutor_mobile.ps1`) o los accesos directos `run_web.bat` y `run_movil.bat` (actualizando la IP y el ID de dispositivo en `run_movil.bat` si cambian).
