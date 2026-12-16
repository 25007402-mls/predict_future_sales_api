"""Registro (log) del API en el archivo logs/api.log.

Cada línea queda así:
    2026-12-15 20:10:36 | INFO | mensaje
"""

import logging  # módulo estándar de Python para registros

from app.core.config import LOG_PATH

# Nombre del registro que usan todos los módulos del API
LOGGER_NAME = "api"


def configurar_logs() -> logging.Logger:
    """Prepara el registro para escribir en logs/api.log y en la consola.

    Returns:
        El objeto con el que se escriben los mensajes del API.
    """
    # La carpeta logs/ no se sube a GitHub: se crea si no existe
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(LOGGER_NAME)
    if logger.handlers:  # ya estaba configurado (recarga con --reload)
        return logger
    logger.setLevel(logging.INFO)  # registra INFO, WARNING y ERROR
    formato = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # Salida 1: el archivo logs/api.log (en UTF-8 para las tildes)
    archivo = logging.FileHandler(LOG_PATH, encoding="utf-8")
    archivo.setFormatter(formato)
    logger.addHandler(archivo)
    # Salida 2: la consola donde corre uvicorn
    consola = logging.StreamHandler()
    consola.setFormatter(formato)
    logger.addHandler(consola)
    return logger


# Objeto que importan los demás módulos para escribir en el registro
logger = configurar_logs()
