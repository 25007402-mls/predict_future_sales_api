# API de predicción de ventas: Predict Future Sales

API en **FastAPI** que expone el pipeline completo del Proyecto #2
(`models/full_pipeline_mar.pkl`) para estimar las unidades que vende un
producto en una tienda durante un mes (`item_cnt_month`).

Repositorio del entrenamiento (Proyectos #1 y #2):
https://github.com/25007402-mls/Predict_Future_Sales_25007402

## Estructura

```
predict_future_sales_api/
├── app/
│   ├── main.py              # Crea la aplicación FastAPI
│   ├── api/routes/          # Endpoints
│   ├── core/config.py       # Rutas del modelo y constantes
│   ├── schemas/             # Formato de los JSON de entrada y salida
│   └── services/model.py    # Carga del modelo y predicción
├── predict_future_sales/    # Módulo que necesita el .pkl para cargarse
├── models/full_pipeline_mar.pkl
└── requirements.txt
```

## Cómo levantar el API

```bash
cd predict_future_sales_api
pip install -r requirements.txt
uvicorn app.main:app --reload        # http://127.0.0.1:8000
```

Documentación interactiva (Swagger): http://127.0.0.1:8000/docs
