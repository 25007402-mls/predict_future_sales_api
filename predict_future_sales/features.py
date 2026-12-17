"""Operadores propios del pipeline de Predict Future Sales.

Copia del módulo ``predict_future_sales.features`` del repositorio de
entrenamiento (Proyectos #1 y #2). El archivo ``full_pipeline_mar.pkl`` guarda
objetos de estas clases, así que para cargarlo Python necesita encontrarlas
en la misma ruta de importación. La lógica es idéntica a la original; solo se
reacomodaron las líneas a 79 caracteres y se agregaron tipos y docstrings
(PEP 8 y estilo Google).
"""

import numpy as np  # cálculos numéricos con arreglos
import pandas as pd  # tablas de datos
from sklearn.base import (  # clases base de los operadores de sklearn
    BaseEstimator,
    TransformerMixin,
)

# Tabla de entrada del pipeline (shop_id, item_id, date_block_num, ...)
Tabla = pd.DataFrame


class Mapper(BaseEstimator, TransformerMixin):
    """Crea o reemplaza una columna aplicando un diccionario a otra columna.

    Args:
        origen: Columna que se lee.
        destino: Columna que se escribe (puede ser la misma).
        mapa: Diccionario {valor: valor nuevo}.
        conservar: True = lo que no está en el mapa queda igual; False = lo
            que no está en el mapa queda vacío (NaN).
    """

    def __init__(
        self, origen: str, destino: str, mapa: dict, conservar: bool = False
    ) -> None:
        """Guarda los parámetros (sklearn exige no transformarlos aquí)."""
        self.origen = origen
        self.destino = destino
        self.mapa = mapa
        self.conservar = conservar

    def fit(self, X: Tabla, y: object = None) -> "Mapper":
        """No aprende nada: el mapa ya está definido."""
        # Marca de sklearn: el operador ya está ajustado
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X: Tabla) -> Tabla:
        """Devuelve una copia de X con la columna destino."""
        X = X.copy()  # no se modifica la tabla original
        # Busca cada valor en el diccionario
        nuevo = X[self.origen].map(self.mapa)
        if self.conservar:
            # Los valores que no están en el diccionario quedan como estaban
            nuevo = nuevo.fillna(X[self.origen]).astype(X[self.origen].dtype)
        elif pd.api.types.is_numeric_dtype(nuevo):
            # Resultado numérico: tipo compacto que admite vacíos
            nuevo = nuevo.astype("float32")
        X[self.destino] = nuevo
        return X


class CaracteristicasHistoricas(BaseEstimator, TransformerMixin):
    """Crea las variables que dependen del historial de ventas.

    Para cada fila usa solo meses anteriores al que se predice.

    Args:
        historial: Ventas mensuales (date_block_num, shop_id, item_id,
            cantidad, precio).
        mapa_categoria: Diccionario {item_id: item_category_id}.
        lags: Rezagos del par tienda-producto.
        item_mean_lags: Rezagos del promedio del producto.
        target_clip: Rango del target para calcular los promedios.
    """

    def __init__(
        self,
        historial: Tabla,
        mapa_categoria: dict,
        lags: list[int],
        item_mean_lags: list[int],
        target_clip: list[int],
    ) -> None:
        """Guarda los parámetros (sklearn exige no transformarlos aquí)."""
        self.historial = historial
        self.mapa_categoria = mapa_categoria
        self.lags = lags
        self.item_mean_lags = item_mean_lags
        self.target_clip = target_clip

    # ------------------------------------------ tablas de consulta
    def _preparar(self) -> None:
        """Convierte el historial en matrices (mes, tienda, producto)."""
        h = self.historial
        # Índices enteros de mes, tienda y producto
        m, s, i = (
            h[c].to_numpy().astype("int64")
            for c in ["date_block_num", "shop_id", "item_id"]
        )
        # Categoría de cada producto
        cat_de_item = pd.Series(self.mapa_categoria)
        # Dimensiones; la última posición de tienda, producto y categoría
        # se reserva para valores desconocidos
        n_mes = m.max() + 1
        n_tienda = s.max() + 2
        n_item = int(cat_de_item.index.max()) + 2
        n_cat = int(cat_de_item.max()) + 2
        # Por defecto, categoría desconocida
        cat = np.full(n_item, n_cat - 1)
        cat[cat_de_item.index] = cat_de_item.to_numpy()

        # Meses sin ventas = 0
        cantidad = np.zeros((n_mes, n_tienda, n_item), dtype="float32")
        cantidad[m, s, i] = h["cantidad"]
        # Target recortado, para los promedios
        recortada = h["cantidad"].to_numpy().clip(*self.target_clip)

        # Tiendas, productos y productos por categoría de cada mes
        tiendas_mes = h.groupby("date_block_num")["shop_id"].nunique()
        tiendas_mes = tiendas_mes.to_numpy()
        activos = np.zeros((n_mes, n_item), dtype=bool)
        activos[m, i] = True  # productos con ventas en cada mes
        items_mes = activos.sum(axis=1)
        items_cat = np.zeros((n_mes, n_cat))
        # Productos activos por categoría
        np.add.at(
            items_cat,
            (np.nonzero(activos)[0], cat[np.nonzero(activos)[1]]),
            1,
        )

        def suma(forma: tuple, indices: tuple) -> np.ndarray:
            """Suma de unidades recortadas por segmento."""
            total = np.zeros(forma)
            np.add.at(total, indices, recortada)
            return total

        # Promedios sobre la cuadrícula con ceros:
        # unidades / número de pares del segmento.
        # Evita dividir entre 0 en categorías sin productos activos
        divisor_cat = np.maximum(items_cat, 1)
        self._cantidad = cantidad
        self._media_item = (
            suma((n_mes, n_item), (m, i)) / tiendas_mes[:, None]
        ).astype("float32")
        self._media_tienda = (
            suma((n_mes, n_tienda), (m, s)) / items_mes[:, None]
        ).astype("float32")
        self._media_cat = (
            suma((n_mes, n_cat), (m, cat[i]))
            / (divisor_cat * tiendas_mes[:, None])
        ).astype("float32")
        self._media_tienda_cat = (
            suma((n_mes, n_tienda, n_cat), (m, s, cat[i]))
            / divisor_cat[:, None, :]
        ).astype("float32")

        # Último precio conocido: en la fila t solo hay precios de meses
        # anteriores a t
        precio = (
            h.groupby(["date_block_num", "item_id"])["precio"]
            .mean()
            .unstack()
            .reindex(index=range(n_mes + 1), columns=range(n_item))
        )
        self._precio = precio.ffill().shift(1).to_numpy(dtype="float32")

        # Primer mes con ventas del producto y del par (999 = nunca)
        self._primera_item = np.full(n_item, 999)
        np.minimum.at(self._primera_item, i, m)
        self._primera_par = np.full((n_tienda, n_item), 999)
        # Solo ventas, no devoluciones netas
        positivas = h["cantidad"].to_numpy() > 0
        np.minimum.at(
            self._primera_par,
            (s[positivas], i[positivas]),
            m[positivas],
        )

        # Días de cada mes del calendario (mes 0 = enero de 2013)
        self._dias = pd.period_range(
            "2013-01", periods=n_mes + 120, freq="M"
        ).days_in_month.to_numpy()

    def fit(
        self, X: Tabla, y: object = None
    ) -> "CaracteristicasHistoricas":
        """Arma las matrices de consulta a partir del historial."""
        # Marca de sklearn: el operador ya está ajustado
        self.n_features_in_ = X.shape[1]
        # Matrices de consulta a partir del historial
        self._preparar()
        return self

    def __getstate__(self) -> dict:
        """Estado que se guarda en el .pkl (sin las matrices)."""
        # Al guardar el .pkl se omiten las matrices (pesan mucho): se
        # reconstruyen desde el historial
        return {
            k: v
            for k, v in super().__getstate__().items()
            if not (k.startswith("_") and isinstance(v, np.ndarray))
        }

    # ------------------------------------------ creación de variables
    def transform(self, X: Tabla) -> Tabla:
        """Agrega lags, promedios, precio, novedad y calendario."""
        if not hasattr(self, "_cantidad"):  # recién cargado desde el .pkl
            self._preparar()
        X = X.copy()  # no se modifica la tabla original
        n_mes, n_tienda, n_item = self._cantidad.shape
        n_cat = self._media_cat.shape[1]
        # Mes que se predice
        t = X["date_block_num"].to_numpy().astype("int64")

        def posicion(columna: str, n: int) -> np.ndarray:
            """Posición de cada valor; desconocidos o vacíos van a la
            última posición reservada."""
            v = X[columna].fillna(n - 1).to_numpy().astype("int64")
            return np.where((v >= 0) & (v < n), v, n - 1)

        s = posicion("shop_id", n_tienda)
        i = posicion("item_id", n_item)
        c = posicion("item_category_id", n_cat)

        def leer(
            matriz: np.ndarray, k: int, *indices: np.ndarray
        ) -> np.ndarray:
            """Valor de la matriz k meses antes de t; vacío (NaN) si ese
            mes no está en el historial."""
            existe = (t - k >= 0) & (t - k < n_mes)
            valores = np.full(len(t), np.nan, dtype="float32")
            valores[existe] = matriz[
                (t[existe] - k, *(x[existe] for x in indices))
            ]
            return valores

        # Lags del par y promedios por segmento de meses anteriores
        for k in self.lags:
            X[f"lag_{k}"] = leer(self._cantidad, k, s, i)
        for k in self.item_mean_lags:
            X[f"item_media_lag_{k}"] = leer(self._media_item, k, i)
        X["tienda_media_lag_1"] = leer(self._media_tienda, 1, s)
        X["categoria_media_lag_1"] = leer(self._media_cat, 1, c)
        X["tienda_categoria_media_lag_1"] = leer(
            self._media_tienda_cat, 1, s, c
        )

        # Precio y novedad, con información hasta t-1
        X["precio_ultimo"] = self._precio[np.minimum(t, n_mes), i]
        # 0 si es nuevo
        X["meses_desde_lanzamiento"] = np.maximum(
            t - self._primera_item[i], 0
        ).astype("float32")
        # 1 si no tiene ventas previas
        X["producto_nuevo"] = (self._primera_item[i] >= t).astype("float32")
        # 1 si el par ya vendió antes
        X["par_con_historial"] = (
            self._primera_par[s, i] < t
        ).astype("float32")

        # Calendario del mes t (se conoce a futuro)
        # 1 = enero ... 12 = diciembre
        X["mes_del_anio"] = (t % 12 + 1).astype("float32")
        X["dias_mes"] = self._dias[t].astype("float32")
        # El número de mes no es una variable del modelo
        return X.drop(columns="date_block_num")
