-- =============================================================================
-- HU16: Auditoría y endurecimiento de Row Level Security (RLS) en Supabase
-- =============================================================================
-- Ejecutar en Supabase Dashboard -> SQL Editor (revisar primero en staging).
-- Objetivo:
--   1) Listar qué tablas de negocio NO tienen RLS habilitado.
--   2) Habilitar RLS en tablas clínicas, de pacientes e interacción.
--   3) Mantener acceso completo para FastAPI (rol postgres/service_role, que
--      omite RLS) y restringir acceso directo desde el cliente con anon key.
-- =============================================================================

-- 1) DIAGNÓSTICO PREVIO: tablas sin RLS en los esquemas de negocio
SELECT
    n.nspname AS esquema,
    c.relname AS tabla,
    c.relrowsecurity AS rls_habilitado
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE c.relkind = 'r'
  AND n.nspname IN ('usuarios', 'clinico', 'nutricion', 'interaccion', 'heuristico', 'seguridad', 'referencia')
ORDER BY c.relrowsecurity ASC, n.nspname, c.relname;

-- 2) ENDURECIMIENTO: habilitar RLS en tablas sensibles si existen.
--    Nota: sin políticas SELECT/INSERT/UPDATE/DELETE para `anon`,
--    el acceso público directo queda bloqueado por defecto (default-deny).
--    El backend FastAPI (DATABASE_URL / service_role) sigue funcionando normalmente.
DO $$
DECLARE
    tbl text;
    tablas_sensibles text[] := ARRAY[
        'usuarios.paciente',
        'usuarios.tutor_paciente',
        'usuarios.usuario_rol',
        'clinico.control_paciente',
        'clinico.diagnostico_paciente',
        'clinico.control_condicion_activa',
        'clinico.alergia_paciente_ingrediente',
        'clinico.alergia_paciente_subgrupo',
        'clinico.restriccion_paciente',
        'clinico.validacion_control_nutricional_mensual',
        'interaccion.plan_nutricional',
        'interaccion.plan_item',
        'interaccion.seguimiento_plan_item',
        'interaccion.preferencia_paciente',
        'interaccion.evaluacion_receta'
    ];
BEGIN
    FOREACH tbl IN ARRAY tablas_sensibles LOOP
        IF to_regclass(tbl) IS NOT NULL THEN
            EXECUTE format('ALTER TABLE %s ENABLE ROW LEVEL SECURITY', tbl);
        END IF;
    END LOOP;
END $$;

-- 3) POLÍTICAS MÍNIMAS PARA REALTIME / LECTURA AUTENTICADA (opcional - revisar)
--    Asegura que los usuarios autenticados solo lean filas permitidas:
--    - Administradores, médicos y nutricionistas necesitan notificaciones Realtime
--      sobre usuarios.paciente, clinico.control_paciente e interaccion.plan_nutricional.
--    - Tutores solo deberían ver pacientes/planes vinculados a su usuario.
--    Descomentar y ajustar según tu función seguridad.is_admin / roles activos:

/*
CREATE OR REPLACE FUNCTION seguridad.has_staff_role(p_uid uuid DEFAULT auth.uid())
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public, usuarios, seguridad
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM usuarios.usuario u
    JOIN usuarios.usuario_rol ur ON ur.id_usuario = u.id
    JOIN usuarios.rol r ON r.id = ur.id_rol
    WHERE u.activo = true
      AND lower(r.nombre) IN ('admin', 'administrador', 'medico', 'médico', 'nutricionista')
      AND (u.auth_user_id = p_uid OR u.id = p_uid)
  );
$$;

REVOKE ALL ON FUNCTION seguridad.has_staff_role(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION seguridad.has_staff_role(uuid) TO authenticated;

DROP POLICY IF EXISTS paciente_select_staff_or_tutor ON usuarios.paciente;
CREATE POLICY paciente_select_staff_or_tutor
ON usuarios.paciente FOR SELECT TO authenticated
USING (
  seguridad.has_staff_role()
  OR EXISTS (
    SELECT 1
    FROM usuarios.tutor_paciente tp
    JOIN usuarios.usuario u ON u.id = tp.id_usuario_tutor
    WHERE tp.id_paciente = paciente.id
      AND coalesce(tp.activo, true) = true
      AND (u.auth_user_id = auth.uid() OR u.id = auth.uid())
  )
);

DROP POLICY IF EXISTS control_paciente_select_staff_or_tutor ON clinico.control_paciente;
CREATE POLICY control_paciente_select_staff_or_tutor
ON clinico.control_paciente FOR SELECT TO authenticated
USING (
  seguridad.has_staff_role()
  OR EXISTS (
    SELECT 1
    FROM usuarios.tutor_paciente tp
    JOIN usuarios.usuario u ON u.id = tp.id_usuario_tutor
    WHERE tp.id_paciente = control_paciente.id_paciente
      AND coalesce(tp.activo, true) = true
      AND (u.auth_user_id = auth.uid() OR u.id = auth.uid())
  )
);

DROP POLICY IF EXISTS plan_nutricional_select_staff_or_tutor ON interaccion.plan_nutricional;
CREATE POLICY plan_nutricional_select_staff_or_tutor
ON interaccion.plan_nutricional FOR SELECT TO authenticated
USING (
  seguridad.has_staff_role()
  OR EXISTS (
    SELECT 1
    FROM usuarios.tutor_paciente tp
    JOIN usuarios.usuario u ON u.id = tp.id_usuario_tutor
    WHERE tp.id_paciente = plan_nutricional.id_paciente
      AND coalesce(tp.activo, true) = true
      AND (u.auth_user_id = auth.uid() OR u.id = auth.uid())
  )
);
*/

-- 4) VERIFICACIÓN FINAL: políticas activas creadas
SELECT schemaname, tablename, policyname, cmd, roles
FROM pg_policies
WHERE schemaname IN ('usuarios', 'clinico', 'interaccion', 'seguridad')
ORDER BY schemaname, tablename, policyname;
