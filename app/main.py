"""Punto de entrada del API: crea la aplicación y registra las rutas.

Se levanta con:  uvicorn app.main:app --reload
"""

from collections.abc import AsyncIterator  # tipo del ciclo de vida
from contextlib import asynccontextmanager  # inicio y cierre del API

from fastapi import FastAPI  # framework del API

from app.api.routes import health, predict
from app.core.config import APP_DESCRIPTION, APP_TITLE, APP_VERSION
from app.core.logs import logger
from app.services.model import cargar_modelo


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
    """Lo de antes del ``yield`` corre una vez al iniciar el API."""
    logger.info("Iniciando el API")
    cargar_modelo()  # el modelo se carga una sola vez, aquí
    yield  # el API atiende solicitudes mientras está aquí
    logger.info("API detenido")


# Aplicación principal; título y descripción se ven en /docs
app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    lifespan=ciclo_de_vida,
)

# Registro de las rutas de cada archivo de app/api/routes
app.include_router(health.router)
app.include_router(predict.router)
