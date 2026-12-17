"""Punto de entrada del API: crea la aplicación y registra las rutas.

Se levanta con:  uvicorn app.main:app --reload
"""

from collections.abc import AsyncIterator  # tipo del ciclo de vida
from contextlib import asynccontextmanager  # inicio y cierre del API

from fastapi import FastAPI, Request, status  # framework del API
from fastapi.exceptions import RequestValidationError  # JSON inválido
from fastapi.responses import JSONResponse  # respuesta JSON a mano

from app.api.routes import health, predict
from app.core.config import APP_DESCRIPTION, APP_TITLE, APP_VERSION
from app.core.errores import traducir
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


@app.exception_handler(RequestValidationError)
async def error_de_validacion(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Responde 422 con la causa en español dentro de ``detail``.

    Conserva el formato de FastAPI (lista con ``loc``, ``msg`` y
    ``type``) y solo cambia el mensaje al español.
    """
    detalle = [
        {"loc": list(e["loc"]), "msg": traducir(e), "type": e["type"]}
        for e in exc.errors()
    ]
    logger.warning("%s | respuesta 422 | %s", request.url.path, detalle)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": detalle},
    )
