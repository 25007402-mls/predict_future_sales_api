"""Carga del modelo (una sola vez) y predicción.

El modelo se carga al iniciar el API, no en cada solicitud: leerlo y
preparar el historial de ventas toma unos segundos.
"""

import joblib  # lee el archivo .pkl
import pandas as pd  # tablas de datos

from app.core.config import MODEL_PATH
from app.core.logs import logger

# Columnas que espera el pipeline, en este orden
COLUMNAS_ENTRADA = ["shop_id", "item_id", "date_block_num"]

# Estado del modelo: se llena en cargar_modelo()
_pipeline = None  # el pipeline completo, o None si no cargó
_error_carga: str | None = None  # motivo si la carga falló


def cargar_modelo() -> None:
    """Carga el pipeline desde models/ y lo deja listo para predecir.

    Hace una predicción de prueba para que el pipeline arme sus tablas
    internas de historial ahora y no en la primera solicitud. Si algo
    falla, el API sigue arriba y /health informa el problema.
    """
    global _pipeline, _error_carga
    try:
        pipeline = joblib.load(MODEL_PATH)  # lee el archivo .pkl
        # Predicción de prueba: tienda 5, producto 5037, noviembre 2015
        prueba = pd.DataFrame([[5, 5037, 34]], columns=COLUMNAS_ENTRADA)
        pipeline.predict(prueba)
        _pipeline, _error_carga = pipeline, None
        logger.info("Modelo cargado: %s", MODEL_PATH.name)
    except Exception as error:  # archivo faltante, versión distinta...
        _pipeline, _error_carga = None, f"{type(error).__name__}: {error}"
        logger.error("No se pudo cargar el modelo: %s", _error_carga)


def modelo_cargado() -> bool:
    """Indica si el modelo está listo para predecir."""
    return _pipeline is not None


def error_de_carga() -> str | None:
    """Motivo por el que el modelo no cargó (None si cargó bien)."""
    return _error_carga
