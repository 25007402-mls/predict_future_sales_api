"""Punto de entrada del API: crea la aplicación FastAPI.

Se levanta con:  uvicorn app.main:app --reload
"""

from fastapi import FastAPI  # framework del API

from app.core.config import APP_DESCRIPTION, APP_TITLE, APP_VERSION

# Aplicación principal; título y descripción se ven en /docs
app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
)
