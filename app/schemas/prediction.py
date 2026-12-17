"""Esquemas de entrada y salida de los endpoints de predicción.

La entrada usa los mismos nombres de columna que espera el pipeline del
Proyecto #2: ``shop_id``, ``item_id`` y ``date_block_num``. Las tres son
obligatorias (deben venir en el JSON) pero aceptan ``null``. Las columnas
adicionales (por ejemplo ``ID`` de test.csv) se ignoran.
"""

from pydantic import BaseModel, ConfigDict, Field, StrictInt

# Fila 1 de test.csv (ID 0), usada como ejemplo en /docs
EJEMPLO_FILA = {"shop_id": 5, "item_id": 5037, "date_block_num": 34}


class FilaEntrada(BaseModel):
    """Un par tienda-producto y el mes que se quiere predecir.

    ``StrictInt`` rechaza texto ("abc" o "5") con error 422: las columnas
    numéricas deben llegar como números.
    """

    model_config = ConfigDict(
        extra="ignore",  # columnas adicionales: se ignoran
        json_schema_extra={"examples": [EJEMPLO_FILA]},
    )

    # Field(...) = obligatoria; "| None" = acepta null
    shop_id: StrictInt | None = Field(
        ..., description="ID de la tienda (shops.csv, 0 a 59)"
    )
    item_id: StrictInt | None = Field(
        ..., description="ID del producto (items.csv, 0 a 22169)"
    )
    date_block_num: StrictInt | None = Field(
        ...,
        description="Mes consecutivo (0 = enero 2013; 34 = noviembre 2015)",
    )


class PrediccionResponse(BaseModel):
    """Respuesta de POST /predict_one_row."""

    uuid: str = Field(
        description="Identificador único de la solicitud",
        examples=["d52a0ebc-db86-4a21-85a2-a0028d111b5d"],
    )
    item_cnt_month: float = Field(
        description="Unidades estimadas del par en el mes (0 a 20)",
        examples=[0.43],
    )
    timestamp: str = Field(
        description="Fecha y hora de la solicitud (hora de Guatemala)",
        examples=["2026-12-04 20:10:36"],
    )


class ResultadoFila(BaseModel):
    """Resultado de un par en POST /predict_multiple_rows."""

    uuid: str = Field(
        description="Identificador único de esta fila",
        examples=["d52a0ebc-db86-4a21-85a2-a0028d111b5d"],
    )
    item_cnt_month: float | None = Field(
        description="Unidades estimadas; null si la fila tuvo error",
        examples=[0.43],
    )
    timestamp: str = Field(
        description="Fecha y hora de la solicitud (igual para todo el lote)",
        examples=["2026-12-04 20:10:36"],
    )
    error: str | None = Field(
        description="null si salió bien; si no, el motivo del fallo",
        examples=[None],
    )


# Ejemplo de lote para /docs: tres filas de test.csv y una con error
EJEMPLO_LOTE = [
    EJEMPLO_FILA,
    {"shop_id": 5, "item_id": 5320, "date_block_num": 34},
    {"shop_id": 31, "item_id": 20949, "date_block_num": 34},
    {"shop_id": "abc", "item_id": 5037, "date_block_num": 34},
]
