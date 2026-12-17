"""Carga del modelo (una sola vez) y predicción.

El modelo se carga al iniciar el API, no en cada solicitud: leerlo y
preparar el historial de ventas toma unos segundos.

El API no rechaza valores raros: los predice igual y deja una advertencia
en logs/api.log (IDs no vistos al entrenar, valores rellenados, meses o
predicciones fuera del rango esperado).
"""

import math  # para revisar si un número es finito

import joblib  # lee el archivo .pkl
import pandas as pd  # tablas de datos

from app.core.config import (
    MES_A_PREDECIR,
    MODEL_PATH,
    RANGO_MESES,
    RANGO_PREDICCION,
)
from app.core.logs import logger

# Columnas que espera el pipeline, en este orden
COLUMNAS_ENTRADA = ["shop_id", "item_id", "date_block_num"]

# Estado del modelo: se llena en cargar_modelo()
_pipeline = None  # el pipeline completo, o None si no cargó
_error_carga: str | None = None  # motivo si la carga falló
_tiendas_vistas: set[int] = set()  # tiendas con ventas en el historial
_productos_vistos: set[int] = set()  # productos con ventas en el historial
_mapa_tiendas: dict[int, int] = {}  # tiendas duplicadas -> tienda real
_tienda_frecuente: int = 0  # valor para rellenar shop_id vacío


class ErrorDelModelo(Exception):
    """El modelo no pudo dar una predicción válida (se responde 500)."""


def cargar_modelo() -> None:
    """Carga el pipeline desde models/ y lo deja listo para predecir.

    Además guarda qué tiendas y productos se vieron al entrenar (para las
    advertencias) y la tienda más frecuente (para rellenar vacíos). Hace
    una predicción de prueba para que el pipeline arme sus tablas internas
    ahora y no en la primera solicitud. Si algo falla, el API sigue
    arriba y /health informa el problema.
    """
    global _pipeline, _error_carga, _tiendas_vistas, _productos_vistos
    global _mapa_tiendas, _tienda_frecuente
    try:
        pipeline = joblib.load(MODEL_PATH)  # lee el archivo .pkl
        # El historial de ventas mensuales vive dentro del pipeline
        historial = pipeline.named_steps["caracteristicas_historicas"]
        historial = historial.historial
        _tiendas_vistas = set(historial["shop_id"].astype(int))
        _productos_vistos = set(historial["item_id"].astype(int))
        # Tienda con más registros: valor más frecuente de shop_id
        _tienda_frecuente = int(historial["shop_id"].mode().iloc[0])
        # Tiendas duplicadas (0, 1, 11) que el pipeline une con otra
        _mapa_tiendas = pipeline.named_steps["mapa_tiendas"].mapa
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


def _preparar_fila(fila: dict) -> tuple[dict, list[str]]:
    """Rellena los vacíos que el pipeline no soporta y revisa la fila.

    Args:
        fila: Diccionario con shop_id, item_id y date_block_num.

    Returns:
        La fila lista para el pipeline y la lista de advertencias.
    """
    fila = {col: fila.get(col) for col in COLUMNAS_ENTRADA}  # solo las 3
    avisos: list[str] = []

    # shop_id vacío: el pipeline falla, se rellena con la más frecuente
    if fila["shop_id"] is None:
        fila["shop_id"] = _tienda_frecuente
        avisos.append(
            f"shop_id vacío: se imputó con la tienda más frecuente "
            f"({_tienda_frecuente})"
        )
    else:
        # Las tiendas duplicadas se revisan con su ID unificado
        tienda = _mapa_tiendas.get(fila["shop_id"], fila["shop_id"])
        if tienda not in _tiendas_vistas:
            avisos.append(
                f"shop_id={fila['shop_id']} no se vio en el entrenamiento"
            )

    # item_id vacío: el pipeline lo soporta (producto sin historial)
    if fila["item_id"] is None:
        avisos.append(
            "item_id vacío: el pipeline lo imputa como producto sin "
            "historial"
        )
    elif fila["item_id"] not in _productos_vistos:
        avisos.append(
            f"item_id={fila['item_id']} no se vio en el entrenamiento"
        )

    # date_block_num vacío: el pipeline falla, se rellena con el mes 34
    if fila["date_block_num"] is None:
        fila["date_block_num"] = MES_A_PREDECIR
        avisos.append(
            f"date_block_num vacío: se imputó con {MES_A_PREDECIR} "
            f"(noviembre 2015)"
        )
    elif not RANGO_MESES[0] <= fila["date_block_num"] <= RANGO_MESES[1]:
        avisos.append(
            f"date_block_num={fila['date_block_num']} fuera del rango "
            f"esperado ({RANGO_MESES[0]} a {RANGO_MESES[1]})"
        )
    return fila, avisos


def _como_tabla(filas: list[dict]) -> pd.DataFrame:
    """Arma el DataFrame que recibe el pipeline (vacío de item = NaN)."""
    return pd.DataFrame(filas, columns=COLUMNAS_ENTRADA).astype("float64")


def predecir_filas(
    filas: list[dict], ids: list[str]
) -> list[tuple[float | None, str | None]]:
    """Predice item_cnt_month para varias filas con una sola llamada.

    Args:
        filas: Diccionarios con shop_id, item_id y date_block_num.
        ids: uuid de cada fila, para identificarla en el log.

    Returns:
        Por cada fila, en el mismo orden: (predicción, None) si salió
        bien o (None, motivo) si el modelo no pudo predecirla.

    Raises:
        ErrorDelModelo: Si el modelo no está cargado.
    """
    if _pipeline is None:
        raise ErrorDelModelo("El modelo no está cargado")

    # 1) Rellenar vacíos y anotar advertencias de cada fila en el log
    preparadas = []
    for fila, uid in zip(filas, ids):
        lista, avisos = _preparar_fila(fila)
        for aviso in avisos:
            logger.warning("uuid=%s | %s", uid, aviso)
        preparadas.append(lista)

    # 2) Una sola llamada al modelo para todas las filas
    try:
        valores = list(_pipeline.predict(_como_tabla(preparadas)))
    except Exception:
        # Si el lote falla, se predice fila por fila para saber cuál fue
        valores = []
        for lista, uid in zip(preparadas, ids):
            try:
                valores.append(_pipeline.predict(_como_tabla([lista]))[0])
            except Exception as error:
                motivo = f"El modelo no pudo predecir la fila: {error}"
                logger.error("uuid=%s | %s", uid, motivo)
                valores.append(motivo)  # texto = fila con error

    # 3) Revisar cada predicción: numérica, finita y dentro del rango
    resultados: list[tuple[float | None, str | None]] = []
    for valor, uid in zip(valores, ids):
        if isinstance(valor, str):  # error del paso anterior
            resultados.append((None, valor))
            continue
        valor = float(valor)  # de numpy a float de Python (para el JSON)
        if not math.isfinite(valor):  # NaN o infinito
            motivo = "El modelo generó un valor no numérico o infinito"
            logger.error("uuid=%s | %s", uid, motivo)
            resultados.append((None, motivo))
            continue
        if not RANGO_PREDICCION[0] <= valor <= RANGO_PREDICCION[1]:
            logger.warning(
                "uuid=%s | predicción %.4f fuera del rango esperado "
                "(%s a %s)",
                uid, valor, *RANGO_PREDICCION,
            )
        resultados.append((valor, None))
    return resultados
