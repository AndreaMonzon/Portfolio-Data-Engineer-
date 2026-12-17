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




## Análisis SQL

La carpeta `sql/` contiene 8 queries de análisis sobre `ANALITICdesa.TABLA_IPC_API`:

| Query | Qué responde | Concepto SQL |
|---|---|---|
| `01_ranking_rubros.sql` | Top 3 rubros por mes | `ROW_NUMBER() OVER` |
| `02_variacion_acumulada.sql` | Variación acumulada anual | `EXP(SUM(LN(...)))` |
| `03_outliers_zscore.sql` | Outliers por rubro | CTE + `STDDEV` + `NULLIF` |
| `04_media_movil.sql` | Media móvil 3 meses | `AVG() OVER (ROWS BETWEEN ...)` |
| `05_rubro_vs_general.sql` | Rubro vs nivel general | Self-join |
| `06_estacionalidad.sql` | Variación promedio por mes | `CASE WHEN` en `AVG` |
| `07_top_interanual.sql` | Top rubros interanual | `DENSE_RANK() OVER` |
| `08_brecha_im_ia.sql` | Brecha mensual vs interanual | Agregaciones múltiples |

Para ejecutarlas:

```powershell
python scripts\run_sql.py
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

