"""Predicción de ventas de un par tienda-producto (POST /predict_one_row).

Flujo de cada solicitud:
1. FastAPI valida el JSON con FilaEntrada (si falla responde 422).
2. Se genera un uuid y la hora de la solicitud.
3. Se registra la entrada en el log y se le pide la predicción al modelo.
4. Se responde uuid, item_cnt_month y timestamp (500 si el modelo falla).
"""

from datetime import datetime  # fecha y hora de la solicitud
from uuid import uuid4  # identificador único aleatorio

from fastapi import APIRouter, HTTPException, status

from app.core.config import FORMATO_TIMESTAMP, TIMEZONE
from app.core.logs import logger
from app.schemas.prediction import FilaEntrada, PrediccionResponse
from app.services.model import ErrorDelModelo, predecir_filas

# Grupo de rutas de este archivo; la etiqueta las agrupa en /docs
router = APIRouter(tags=["Predicción"])


def _ahora() -> str:
    """Fecha y hora actual de Guatemala como 'YYYY-MM-DD HH:MM:SS'."""
    return datetime.now(TIMEZONE).strftime(FORMATO_TIMESTAMP)


@router.post(
    "/predict_one_row",
    response_model=PrediccionResponse,
    summary="Predice las ventas mensuales de un par tienda-producto",
    responses={
        422: {"description": "Falta una columna o trae texto"},
        500: {"description": "El modelo no dio un valor numérico"},
    },
)
def predict_one_row(fila: FilaEntrada) -> PrediccionResponse:
    """Recibe un par tienda-producto y devuelve las unidades estimadas."""
    uid = str(uuid4())  # identificador de esta solicitud
    momento = _ahora()  # hora en que llegó la solicitud
    entrada = fila.model_dump()  # de objeto Pydantic a diccionario
    logger.info("uuid=%s | /predict_one_row | entrada=%s", uid, entrada)

    try:
        valor, error = predecir_filas([entrada], [uid])[0]
    except ErrorDelModelo as falla:  # p. ej. el modelo no está cargado
        valor, error = None, str(falla)
    if error is not None:
        logger.error("uuid=%s | respuesta 500 | %s", uid, error)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error,
        )

    logger.info("uuid=%s | item_cnt_month=%.4f", uid, valor)
    return PrediccionResponse(
        uuid=uid, item_cnt_month=valor, timestamp=momento
    )
