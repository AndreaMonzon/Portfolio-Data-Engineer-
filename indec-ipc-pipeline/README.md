# INDEC IPC Pipeline

Pipeline ETL que consume la API oficial del INDEC para obtener
el Índice de Precios al Consumidor (IPC) de Argentina, lo transforma
a formato tabular y lo carga en Oracle.

## ¿Qué demuestra este proyecto?

- Consumo de API REST con autenticación JWT (Bearer token).
- Manejo de paginación (limit/offset) y reintentos con backoff.
- Transformación de datos: pivot de formato largo a ancho,
  normalización de unidades, unificación de categorías.
- Carga a Oracle con MERGE (upsert) y manejo de transacciones.
- Tests unitarios con pytest.
- Configuración por variables de entorno.


## Evolución del IPC

![Evolución IPC](docs/ipc_evolucion.png)

*Evolución del IPC Nacional desde diciembre 2016 hasta la última publicación.*

La serie muestra la evolución del IPC Nacional (base dic-2016) desde diciembre 2016 hasta la última publicación. Se observan tres etapas: crecimiento moderado hasta 2022, aceleración pronunciada en 2023-2024, y desaceleración gradual desde 2025. El valor de agosto 2026 (~12.276) implica que los precios se multiplicaron por ~122 respecto a la base.
## Stack

- Python 3.11
- requests, pandas, oracledb
- pytest

## Cómo correrlo

1. Registrarse en https://api.indec.gob.ar y obtener un token.
2. Copiar `.env.example` a `.env` y completar:
   - `INDEC_API_TOKEN`
   - `DB_USER`, `DB_PASS`, `DB_DSN`, `DB_LIB_DIR`
3. `pip install -r requirements.txt`
4. `python -m src.pipeline`
5. `pytest`
