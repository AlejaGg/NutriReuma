import json
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import require_roles
from app.infraestructura.database.db import db_cursor
from app.infraestructura.repositorios.repositorio_ingrediente import (
    RepositorioIngredientePostgres,
)
from app.infraestructura.repositorios.repositorio_receta import (
    RepositorioRecetaPostgres,
)

router = APIRouter(tags=["CRUD Nutrición"])
logger = logging.getLogger(__name__)


@router.get("/crud/momentos")
def listar_momentos_comida_compat(
    _=Depends(require_roles("admin", "medico", "nutricionista", "tutor")),
):
    repo = RepositorioRecetaPostgres()
    return repo.listar_momentos_comida()


@router.get("/crud/tipos-plato")
def listar_tipos_plato_compat(
    _=Depends(require_roles("admin", "medico", "nutricionista", "tutor")),
):
    repo = RepositorioRecetaPostgres()
    return repo.listar_tipos_plato()


@router.get("/crud/recetas/metadatos")
def obtener_metadatos_recetas_compat(
    _=Depends(require_roles("admin", "nutricionista")),
):
    repo = RepositorioRecetaPostgres()
    return repo.obtener_estadisticas_recetas()


@router.get("/crud/recetas")
def crud_recetas_compat(
    q: str = Query(default=""),
    limit: int = Query(default=12),
    offset: int = Query(default=0),
    id_momento: Optional[int] = Query(default=None),
    id_tipo_plato: Optional[int] = Query(default=None),
    include_total: bool = Query(default=False),
    _=Depends(require_roles("admin", "medico", "nutricionista", "tutor")),
):
    repo = RepositorioRecetaPostgres()
    items = repo.listar_recetas(
        consulta=q,
        limite=limit,
        offset=offset,
        id_momento=id_momento,
        id_tipo_plato=id_tipo_plato,
    )
    if include_total:
        return {
            "items": items,
            "total": repo.contar_recetas(
                consulta=q,
                id_momento=id_momento,
                id_tipo_plato=id_tipo_plato,
            ),
        }
    return items


@router.get("/crud/recetas/{id_receta}")
def obtener_receta_detalle_completo(
    id_receta: int,
    id_paciente: Optional[str] = None,
    _=Depends(require_roles("admin", "medico", "nutricionista", "tutor")),
):
    repo = RepositorioRecetaPostgres()
    res = repo.obtener_detalle_completo(id_receta, id_paciente)
    if not res:
        raise HTTPException(status_code=404, detail="Receta no encontrada")
    return res


@router.post("/crud/recetas")
def guardar_receta_completa(
    payload: dict,
    _=Depends(require_roles("admin", "nutricionista")),
):
    repo = RepositorioRecetaPostgres()
    try:
        id_receta = repo.guardar_receta(payload)
        return {
            "success": True,
            "id": id_receta,
            "estado": "APTA_REUMATICA",
            "permitir_guardado": True,
            "mostrar_motivo": False,
        }
    except Exception as e:
        raw_msg = str(e)
        if raw_msg.startswith("__REUMA_BLOCK__"):
            try:
                violaciones = json.loads(raw_msg.replace("__REUMA_BLOCK__", "", 1))
            except Exception:
                violaciones = [raw_msg.replace("__REUMA_BLOCK__", "", 1)]
            raise HTTPException(
                status_code=422,
                detail={
                    "success": False,
                    "estado": "NO_APTA_REUMATICA",
                    "permitir_guardado": False,
                    "mostrar_motivo": True,
                    "motivos": violaciones,
                    "opciones": ["DESCARTAR_RECETA", "CAMBIAR_INGREDIENTE"],
                },
            )
        error_msg = f"Error guardando receta: {raw_msg}"
        logger.exception(error_msg)
        raise HTTPException(status_code=400, detail=error_msg)


@router.delete("/crud/recetas/{id_receta}")
def eliminar_receta_completa(
    id_receta: int,
    _=Depends(require_roles("admin", "nutricionista")),
):
    repo = RepositorioRecetaPostgres()
    exito = repo.eliminar_receta(id_receta)
    return {"success": exito}


@router.patch("/crud/ingredientes/{id_ingrediente}/estado")
def cambiar_estado_ingrediente_compat(
    id_ingrediente: int,
    payload: dict,
    _=Depends(require_roles("admin", "nutricionista")),
):
    repo = RepositorioIngredientePostgres()
    exito = repo.cambiar_estado_ingrediente(id_ingrediente, payload.get("activa", True))
    return {"success": exito}


@router.patch("/crud/recetas/{id_receta}/estado")
def cambiar_estado_receta_compat(
    id_receta: int,
    payload: dict,
    _=Depends(require_roles("admin", "nutricionista")),
):
    repo = RepositorioRecetaPostgres()
    exito = repo.cambiar_estado_receta(id_receta, payload.get("activa", True))
    return {"success": exito}


@router.post("/crud/recetas/{id_receta}/etiquetas/{id_etiqueta}")
def asignar_etiqueta_receta(
    id_receta: int,
    id_etiqueta: int,
    _=Depends(require_roles("admin", "nutricionista")),
):
    """Vincula una etiqueta nutricional a una receta."""
    with db_cursor() as cur:
        cur.execute(
            "INSERT INTO nutricion.receta_etiqueta (id_receta, id_etiqueta) VALUES (%s, %s) ON CONFLICT DO NOTHING",
            (id_receta, id_etiqueta),
        )
        return {"success": True}


@router.delete("/crud/recetas/{id_receta}/etiquetas/{id_etiqueta}")
def desvincular_etiqueta_receta(
    id_receta: int,
    id_etiqueta: int,
    _=Depends(require_roles("admin", "nutricionista")),
):
    """Desvincula una etiqueta nutricional de una receta."""
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM nutricion.receta_etiqueta WHERE id_receta = %s AND id_etiqueta = %s",
            (id_receta, id_etiqueta),
        )
        return {"success": True}
