"""Mensajes de error de validación en español.

Pydantic describe los errores en inglés ("Field required"). Aquí se
traducen los más comunes para que el ``detail`` de las respuestas 422 y el
campo ``error`` de /predict_multiple_rows sean claros para cualquiera.
"""

from typing import Any  # tipo genérico

# Tipo de error de Pydantic -> mensaje en español
MENSAJES = {
    "missing": "falta la columna obligatoria (puede venir como null)",
    "int_type": "debe ser un número entero, no texto",
    "int_parsing": "debe ser un número entero, no texto",
    "int_from_float": "debe ser un número entero, sin decimales",
    "model_type": "la fila debe ser un objeto JSON {...}",
    "model_attributes_type": "el cuerpo debe ser un objeto JSON {...}",
    "list_type": "el cuerpo debe ser un arreglo JSON [...]",
    "too_short": "el arreglo debe traer al menos 1 fila",
    "too_long": "el arreglo puede traer como máximo 1,000 filas",
    "json_invalid": "el JSON está mal escrito",
}


def traducir(error: dict[str, Any]) -> str:
    """Devuelve el mensaje en español de un error de Pydantic.

    Args:
        error: Un error de la lista ``exc.errors()`` de Pydantic.

    Returns:
        Mensaje en español; si el tipo no está traducido, el original.
    """
    return MENSAJES.get(error.get("type", ""), error.get("msg", ""))


def ubicacion(error: dict[str, Any]) -> str:
    """Nombre de la columna donde ocurrió el error (sin 'body' ni índices).

    Args:
        error: Un error de la lista ``exc.errors()`` de Pydantic.

    Returns:
        Por ejemplo ``"shop_id"``; vacío si el error es de todo el cuerpo.
    """
    partes = [str(p) for p in error.get("loc", ()) if p != "body"]
    return ".".join(p for p in partes if not p.isdigit())
