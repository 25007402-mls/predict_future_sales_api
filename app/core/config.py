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

# Zona horaria y formato del timestamp de las respuestas
TIMEZONE = ZoneInfo("America/Guatemala")
FORMATO_TIMESTAMP = "%Y-%m-%d %H:%M:%S"  # p. ej. 2026-12-04 20:10:36

# Mes que se predice (date_block_num 34 = noviembre de 2015). Si llega
# vacío se rellena con este valor.
MES_A_PREDECIR = 34

# Rango esperado de date_block_num: meses del historial (0 = enero 2013)
# hasta el mes a predecir. Fuera de él se predice pero se advierte.
RANGO_MESES = (0, MES_A_PREDECIR)

# Límites de filas por solicitud en /predict_multiple_rows
MIN_FILAS, MAX_FILAS = 1, 1000

# Rango esperado de la predicción: el target se recortó a 0-20 al entrenar
RANGO_PREDICCION = (0.0, 20.0)

# Título y descripción que aparecen en la documentación (/docs)
APP_TITLE = "API de predicción de ventas - Predict Future Sales"
APP_DESCRIPTION = (
    "Predice las unidades que vende un producto en una tienda durante "
    "un mes (item_cnt_month)."
)
APP_VERSION = "1.0.0"
