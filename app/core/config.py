"""Parámetros del servicio: rutas del modelo, mes a predecir y metadatos.

Todo lo que podría cambiar (rutas, límites, zona horaria) vive aquí, para
no tener valores sueltos repartidos por el código.
"""

from pathlib import Path  # rutas de archivos que funcionan en cualquier SO
from zoneinfo import ZoneInfo  # zonas horarias (hora de Guatemala)

# Carpeta raíz del repositorio (dos niveles arriba de este archivo)
ROOT_DIR = Path(__file__).resolve().parents[2]

# Pipeline completo del Proyecto #2: preprocesamiento + modelo ganador
# (HistGradientBoosting). Incluye el historial de ventas para los lags.
MODEL_PATH = ROOT_DIR / "models" / "full_pipeline_mar.pkl"

# Archivo donde se registra cada solicitud y sus advertencias
LOG_PATH = ROOT_DIR / "logs" / "api.log"

# Título y descripción que aparecen en la documentación (/docs)
APP_TITLE = "API de predicción de ventas - Predict Future Sales"
APP_DESCRIPTION = (
    "Predice las unidades que vende un producto en una tienda durante "
    "un mes (item_cnt_month)."
)
APP_VERSION = "1.0.0"
