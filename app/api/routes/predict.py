"""Predicción de ventas: un par tienda-producto (POST /predict_one_row) o
varios a la vez (POST /predict_multiple_rows).

Flujo de cada solicitud:
1. FastAPI valida el JSON (si el cuerpo completo es inválido responde 422).
2. Se genera un uuid y la hora de la solicitud.
3. Se registra la entrada en el log y se le pide la predicción al modelo.
4. Se responde uuid, item_cnt_month y timestamp (500 si el modelo falla).
"""

from datetime import datetime  # fecha y hora de la solicitud
from typing import Annotated, Any  # tipos con información extra
from uuid import uuid4  # identificador único aleatorio

from fastapi import APIRouter, Body, HTTPException, status
from pydantic import ValidationError  # error al validar una fila

from app.core.config import FORMATO_TIMESTAMP, MAX_FILAS, MIN_FILAS
from app.core.config import TIMEZONE
from app.core.errores import traducir, ubicacion
from app.core.logs import logger
from app.schemas.prediction import (
    EJEMPLO_LOTE,
    FilaEntrada,
    PrediccionResponse,
    ResultadoFila,
)
from app.services.model import ErrorDelModelo, predecir_filas

# Grupo de rutas de este archivo; la etiqueta las agrupa en /docs
router = APIRouter(tags=["Predicción"])


def _ahora() -> str:
    """Fecha y hora actual de Guatemala como 'YYYY-MM-DD HH:MM:SS'."""
    return datetime.now(TIMEZONE).strftime(FORMATO_TIMESTAMP)


def _describir(error: dict[str, Any]) -> str:
    """Convierte un error de Pydantic en 'columna: motivo en español'."""
    columna = ubicacion(error)
    return f"{columna}: {traducir(error)}" if columna else traducir(error)


def _error_500(uid: str, motivo: str) -> HTTPException:
    """Registra el fallo del modelo y arma la respuesta 500."""
    logger.error("uuid=%s | respuesta 500 | %s", uid, motivo)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=motivo
    )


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
        raise _error_500(uid, str(falla))
    if error is not None:
        raise _error_500(uid, error)

    logger.info("uuid=%s | item_cnt_month=%.4f", uid, valor)
    return PrediccionResponse(
        uuid=uid, item_cnt_month=valor, timestamp=momento
    )


@router.post(
    "/predict_multiple_rows",
    response_model=list[ResultadoFila],
    summary="Predice las ventas mensuales de 1 a 1,000 pares",
    responses={
        422: {"description": "El cuerpo no es un arreglo de 1 a 1,000"},
        500: {"description": "El modelo no está cargado"},
    },
)
def predict_multiple_rows(
    filas: Annotated[
        list[Any],  # cada fila se valida por separado, más abajo
        Body(
            min_length=MIN_FILAS,
            max_length=MAX_FILAS,
            examples=[EJEMPLO_LOTE],
        ),
    ],
) -> list[ResultadoFila]:
    """Recibe un arreglo de pares y devuelve un resultado por par.

    Los resultados salen en el mismo orden de la entrada. Una fila
    inválida no detiene el lote: trae ``item_cnt_month: null`` y el motivo
    en ``error``; las demás se predicen igual, con una sola llamada al
    modelo. El timestamp es el mismo para todo el lote.
    """
    momento = _ahora()  # una sola hora para todo el lote
    ids = [str(uuid4()) for _ in filas]  # un uuid por fila
    logger.info(
        "lote de %d filas | /predict_multiple_rows | uuids %s ... %s",
        len(filas), ids[0], ids[-1],
    )

    # 1) Validar cada fila por separado; las inválidas guardan su error
    validas: list[dict] = []  # filas que pasaron la validación
    posiciones: list[int] = []  # en qué lugar del lote estaba cada una
    errores: dict[int, str] = {}  # posición -> motivo del error
    for n, (fila, uid) in enumerate(zip(filas, ids)):
        logger.info("uuid=%s | fila %d | entrada=%s", uid, n + 1, fila)
        try:
            validas.append(FilaEntrada.model_validate(fila).model_dump())
            posiciones.append(n)
        except ValidationError as falla:
            # Une los problemas de la fila: "shop_id: debe ser un ..."
            errores[n] = "; ".join(_describir(e) for e in falla.errors())
            logger.warning("uuid=%s | fila inválida | %s", uid, errores[n])

    # 2) Una sola llamada al modelo con todas las filas válidas
    predicciones: dict[int, tuple[float | None, str | None]] = {}
    if validas:
        try:
            resultados = predecir_filas(
                validas, [ids[n] for n in posiciones]
            )
        except ErrorDelModelo as falla:  # el modelo no está cargado
            raise _error_500(ids[0], str(falla))
        predicciones = dict(zip(posiciones, resultados))

    # 3) Armar la respuesta en el mismo orden de la entrada
    respuesta = []
    for n, uid in enumerate(ids):
        valor, error = predicciones.get(n, (None, errores.get(n)))
        if valor is not None:
            logger.info("uuid=%s | item_cnt_month=%.4f", uid, valor)
        respuesta.append(
            ResultadoFila(
                uuid=uid, item_cnt_month=valor, timestamp=momento,
                error=error,
            )
        )
    return respuesta
