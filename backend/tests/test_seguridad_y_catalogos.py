import sys
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

from fastapi import HTTPException

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.api.v1.endpoints.roles.puntos_entrada_perfil import UpdateMyProfileRequest
from app.api.v1.endpoints.roles.puntos_entrada_tutor import (
    _TZ_EC,
    _consumo_dentro_de_horario,
    _verificar_acceso_tutor_paciente,
)
from app.api.v1.simple_cache import _MAX_CACHE_ENTRIES, _cache, cached
from app.core import security
from app.infraestructura.repositorios.base import RepositorioBasePostgres
from app.infraestructura.repositorios.repositorio_perfil import (
    RepositorioPerfilPostgres,
)


class TestSeguridadYRoles(unittest.TestCase):
    def test_user_metadata_no_escala_a_admin(self):
        with patch.object(security, "_is_user_active", return_value=True), patch.object(
            security, "_get_user_roles_from_db", return_value=("tutor", {"tutor"})
        ):
            ctx = security.build_user_context(
                {
                    "sub": "user-123",
                    "email": "tutor@example.com",
                    "role": "authenticated",
                    "user_metadata": {"role": "admin", "rol": "admin", "id_rol": 1},
                    "app_metadata": {},
                }
            )
            self.assertEqual(ctx.role, "tutor")
            self.assertEqual(ctx.roles, {"tutor"})

    def test_rol_en_bd_es_autoritativo_sobre_app_metadata(self):
        with patch.object(security, "_is_user_active", return_value=True), patch.object(
            security, "_get_user_roles_from_db", return_value=("medico", {"medico"})
        ):
            ctx = security.build_user_context(
                {
                    "sub": "user-456",
                    "email": "medico@example.com",
                    "app_metadata": {"role": "admin"},
                }
            )
            self.assertEqual(ctx.role, "medico")
            self.assertEqual(ctx.roles, {"medico"})

    def test_assert_allowed_role_bloquea_no_autorizado(self):
        user = security.UserContext(
            user_id="u1", role="tutor", email="t@example.com", roles={"tutor"}
        )
        with self.assertRaises(HTTPException) as ctx:
            security.assert_allowed_role(user, {"admin", "medico"})
        self.assertEqual(ctx.exception.status_code, 403)

    def test_is_user_active_fail_closed_si_falla_bd(self):
        with patch.object(security, "db_cursor", side_effect=RuntimeError("DB caída")):
            with self.assertRaises(HTTPException) as ctx:
                security._is_user_active("u1", "t@example.com")
            self.assertEqual(ctx.exception.status_code, 503)


class TestCatalogosYPerfil(unittest.TestCase):
    def test_catalogos_sensibles_y_sqli_bloqueados(self):
        invalidos = [
            ("usuarios", "usuario"),
            ("usuarios", "paciente"),
            ("clinico", "control_paciente"),
            ("usuarios", "rol; DROP TABLE usuarios.usuario; --"),
            ("auth", "users"),
            ("seguridad", "log_error"),
        ]
        for esquema, tabla in invalidos:
            with self.subTest(esquema=esquema, tabla=tabla):
                with self.assertRaises(ValueError):
                    RepositorioPerfilPostgres._validar_catalogo_permitido(esquema, tabla)

    def test_catalogos_validos_permitidos(self):
        validos = [
            ("usuarios", "rol"),
            ("usuarios", "catalogo_sexo"),
            ("nutricion", "ingrediente"),
            ("heuristico", "condicion"),
            ("clinico", "catalogo_restriccion_alimentaria"),
            ("interaccion", "catalogo_estado_plan"),
        ]
        for esquema, tabla in validos:
            with self.subTest(esquema=esquema, tabla=tabla):
                RepositorioPerfilPostgres._validar_catalogo_permitido(esquema, tabla)

    def test_update_my_profile_dto_bloquea_mass_assignment(self):
        payload = UpdateMyProfileRequest(
            nombre_completo="Ana Pérez",
            telefono="0999999999",
            id_rol=1,
            roles_asignados=[{"id_rol": 1}],
            activo=True,
            email="evil@example.com",
            username="superadmin",
        )
        dump = payload.model_dump(exclude_none=True)
        self.assertEqual(
            dump,
            {"nombre_completo": "Ana Pérez", "telefono": "0999999999"},
        )

    def test_actualizar_datos_perfil_filtra_campos_privilegiados(self):
        repo = RepositorioPerfilPostgres()
        with patch.object(repo, "actualizar_usuario", return_value=True) as mock_upd:
            ok = repo.actualizar_datos_perfil(
                "auth-1",
                {
                    "nombre_completo": "Tutor Real",
                    "id_rol": 1,
                    "roles_asignados": [{"id_rol": 1}],
                    "activo": False,
                    "email": "otro@example.com",
                },
            )
            self.assertTrue(ok)
            mock_upd.assert_called_once_with(
                "auth-1", {"nombre_completo": "Tutor Real"}
            )


class TestTutorHorarioYIdor(unittest.TestCase):
    def test_consumo_dentro_de_horario_usa_hora_servidor(self):
        ahora = datetime.now(_TZ_EC)
        ventana_valida = {
            "fecha_programada": ahora.date(),
            "hora_inicio": (ahora - timedelta(minutes=10)).time(),
            "hora_fin": (ahora + timedelta(minutes=10)).time(),
        }
        ventana_vencida = {
            "fecha_programada": ahora.date(),
            "hora_inicio": (ahora - timedelta(hours=3)).time(),
            "hora_fin": (ahora - timedelta(hours=2)).time(),
        }
        if ventana_valida["hora_inicio"] <= ahora.time() <= ventana_valida["hora_fin"]:
            self.assertTrue(_consumo_dentro_de_horario(ventana_valida))
        if not (ventana_vencida["hora_inicio"] <= ahora.time() <= ventana_vencida["hora_fin"]):
            self.assertFalse(_consumo_dentro_de_horario(ventana_vencida))

    def test_verificar_acceso_tutor_rechaza_paciente_ajeno(self):
        cur = MagicMock()
        cur.fetchone.return_value = None
        cm = MagicMock()
        cm.__enter__.return_value = cur
        cm.__exit__.return_value = False
        user = security.UserContext(
            user_id="tutor-a", role="tutor", email="a@example.com", roles={"tutor"}
        )
        with patch(
            "app.api.v1.endpoints.roles.puntos_entrada_tutor.db_cursor",
            return_value=cm,
        ):
            with self.assertRaises(HTTPException) as ctx:
                _verificar_acceso_tutor_paciente(user, "paciente-de-otro")
            self.assertEqual(ctx.exception.status_code, 403)


class TestCacheYRepositorioBase(unittest.TestCase):
    def setUp(self):
        _cache.clear()

    def tearDown(self):
        _cache.clear()

    def test_simple_cache_respeta_limite_maximo(self):
        @cached(ttl=60)
        def fn(x):
            return x * 2

        for i in range(_MAX_CACHE_ENTRIES + 40):
            fn(i)
        self.assertLessEqual(len(_cache), _MAX_CACHE_ENTRIES)

    def test_ejecutar_comando_seguro_con_returning_vacio(self):
        repo = RepositorioBasePostgres()
        cur = MagicMock()
        cur.description = [("id",)]
        cur.fetchone.return_value = None
        cm = MagicMock()
        cm.__enter__.return_value = cur
        cm.__exit__.return_value = False
        with patch(
            "app.infraestructura.repositorios.base.db_cursor",
            return_value=cm,
        ):
            self.assertIsNone(
                repo.ejecutar_comando("DELETE FROM t WHERE id = %s RETURNING id", (1,))
            )


if __name__ == "__main__":
    unittest.main()
