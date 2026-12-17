# API de predicción de ventas: Predict Future Sales

API en **FastAPI** que expone el pipeline completo del Proyecto #2
(`models/full_pipeline_mar.pkl`) para estimar las unidades que vende un
producto en una tienda durante un mes (`item_cnt_month`).

## Cómo levantar el API

```bash
cd predict_future_sales_api
pip install -r requirements.txt
uvicorn app.main:app --reload        # http://127.0.0.1:8000
```

- Documentación interactiva (Swagger): http://127.0.0.1:8000/docs
- En Windows, si el sistema bloquea `uvicorn.exe`, usar
  `python -m uvicorn app.main:app --reload`.
- Las versiones de `requirements.txt` coinciden con las del
  entrenamiento (Python 3.11).

## Archivo del modelo

`models/full_pipeline_mar.pkl` ya viene en el repositorio (7.9 MB). Se
genera con el notebook `04_model_training_n_tunning` del repositorio de
entrenamiento:
https://github.com/25007402-mls/Predict_Future_Sales_25007402

El `.pkl` necesita el módulo `predict_future_sales/features.py` (copiado
de ese repositorio) para poder cargarse.

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Indica si el API está activo y el modelo cargado |
| POST | `/predict_one_row` | Predice las ventas mensuales de un par tienda-producto |
| POST | `/predict_multiple_rows` | Predice las ventas mensuales de 1 a 1,000 pares tienda-producto |

## Columnas de entrada

Las mismas que espera el pipeline. Las tres son **obligatorias** (deben
venir en el JSON) pero aceptan `null`; las columnas adicionales se
ignoran.

| Columna | Descripción | Tipo | Valores válidos |
|---|---|---|---|
| `shop_id` | ID de la tienda (`shops.csv`) | entero o `null` | 0 a 59; `null` se rellena con la tienda más frecuente (31) |
| `item_id` | ID del producto (`items.csv`) | entero o `null` | 0 a 22169; `null` = producto sin historial |
| `date_block_num` | Mes consecutivo (0 = enero 2013) | entero o `null` | 0 a 34; el mes a predecir es 34 (noviembre 2015); `null` se rellena con 34 |

Las ventas de meses anteriores (lags), los promedios y el último precio
**no se envían**: el pipeline los calcula con el historial de ventas que
trae guardado, según la tienda, el producto y el mes.

## Ejemplo

```bash
curl -X POST http://127.0.0.1:8000/predict_one_row \
  -H "Content-Type: application/json" \
  -d '{"shop_id": 5, "item_id": 5037, "date_block_num": 34}'
```

Respuesta (200):

```json
{
  "uuid": "86608009-538d-4185-b9e2-1b191faef31c",
  "item_cnt_month": 0.4334767544917353,
  "timestamp": "2026-12-16 21:06:59"
}
```

`timestamp` es la hora de Guatemala con formato `YYYY-MM-DD HH:MM:SS`.

### Varios pares

El cuerpo es un **arreglo JSON** (sin llave contenedora) de 1 a 1,000
filas. La respuesta trae un resultado por fila, en el mismo orden, con el
mismo `timestamp` para todo el lote. Una fila inválida no detiene el
lote: trae `item_cnt_month: null` y el motivo en `error`.

```bash
curl -X POST http://127.0.0.1:8000/predict_multiple_rows \
  -H "Content-Type: application/json" \
  -d '[{"shop_id": 5, "item_id": 5037, "date_block_num": 34},
       {"shop_id": "abc", "item_id": 5037, "date_block_num": 34}]'
```

```json
[
  {"uuid": "ad81d2a2-...", "item_cnt_month": 0.4334767544917353,
   "timestamp": "2026-12-16 21:21:21", "error": null},
  {"uuid": "0fda1c3f-...", "item_cnt_month": null,
   "timestamp": "2026-12-16 21:21:21",
   "error": "shop_id: debe ser un número entero, no texto"}
]
```

## Errores

| Código | Cuándo |
|---|---|
| 422 | `/predict_one_row`: falta una columna obligatoria o una columna numérica trae texto. `/predict_multiple_rows`: el cuerpo no es un arreglo, está vacío o tiene más de 1,000 filas. `detail` indica la causa en español |
| 500 | El modelo genera un valor no numérico o infinito, o no puede predecir la fila (en el lote, solo esa fila trae el `error`) |

## Registro (logs)

Cada solicitud se guarda en `logs/api.log` con su `uuid`. El API no
rechaza valores raros: responde igual y deja una advertencia por IDs no
vistos en el entrenamiento, valores imputados, meses fuera de 0 a 34 y
predicciones fuera del rango esperado (0 a 20). El API no valida la
coherencia entre columnas; eso le corresponde a la web app.

## Estructura

```
predict_future_sales_api/
├── app/
│   ├── main.py              # Crea la aplicación y carga el modelo
│   ├── api/routes/          # Endpoints: health.py, predict.py
│   ├── core/                # config.py, logs.py (registro), errores.py
│   ├── schemas/             # Formato de los JSON de entrada y salida
│   └── services/model.py    # Carga del modelo y predicción
├── predict_future_sales/    # Módulo que necesita el .pkl para cargarse
├── models/full_pipeline_mar.pkl
└── requirements.txt
```

## Flujo de trabajo con git

Cada etapa se desarrolló en su propia rama, creada a partir de la
anterior, y se revisó con un Pull Request hacia `main`:

`feature/health` → `feature/predict-one-row` → `feature/predict-multiple-rows` → `feature/ajustes-auditoria`

Al terminar y auditar el proyecto, la última rama se unió a `main`
(merge). Así `main` tiene la **versión final y probada**, que es la que ve
cualquiera que abra el repositorio o lo clone, y las ramas y los Pull
Requests se conservan como historial de cada etapa.
