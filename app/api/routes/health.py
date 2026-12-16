"""Estado del API y del modelo cargado (GET /health)."""

from fastapi import APIRouter, Response, status  # rutas y códigos HTTP

from app.core.config import MODEL_PATH
from app.schemas.health import HealthResponse
from app.services.model import error_de_carga, modelo_cargado

# Grupo de rutas de este archivo; la etiqueta las agrupa en /docs
router = APIRouter(tags=["Estado"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Indica si el API está activo y el modelo cargado",
    responses={503: {"description": "El modelo no se pudo cargar"}},
)
def health(response: Response) -> HealthResponse:
    """Devuelve 200 si el modelo está listo y 503 si no cargó."""
    listo = modelo_cargado()
    if not listo:
        # 503 = servicio no disponible: el API vive pero no puede predecir
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(
        estado="activo",
        modelo_cargado=listo,
        modelo=MODEL_PATH.name,
        detalle=error_de_carga(),
    )
