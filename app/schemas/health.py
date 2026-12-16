"""Esquema de la respuesta de GET /health."""

from pydantic import BaseModel, Field  # validación de datos


class HealthResponse(BaseModel):
    """Estado del API y del modelo."""

    estado: str = Field(
        description="'activo' si el API responde",
        examples=["activo"],
    )
    modelo_cargado: bool = Field(
        description="True si el modelo se cargó correctamente",
        examples=[True],
    )
    modelo: str = Field(
        description="Nombre del archivo del modelo",
        examples=["full_pipeline_mar.pkl"],
    )
    detalle: str | None = Field(
        default=None,
        description="Motivo del fallo si el modelo no cargó",
        examples=[None],
    )
