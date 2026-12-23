# INDEC IPC Pipeline


Pipeline ETL que consume la API oficial del INDEC para obtener el Índice de Precios al Consumidor (IPC) de Argentina, lo transforma a formato tabular, lo carga en Oracle y lo analiza con SQL avanzado.

---

## ¿Qué demuestra este proyecto?

- **Consumo de API REST** con autenticación JWT (Bearer token).
- **Paginación** (`limit`/`offset`) y **reintentos con backoff** ante errores 429/5xx.
- **Transformación de datos**: pivot de formato largo a ancho, normalización de unidades, unificación de categorías con casing inconsistente.
- **Carga a Oracle** con `MERGE` (upsert) y manejo de transacciones.
- **Análisis SQL avanzado**: window functions (`ROW_NUMBER`, `DENSE_RANK`, `AVG OVER`), CTEs, self-joins, cálculo de z-scores, variación acumulada con logaritmos, pivot manual con `CASE WHEN`.
- **Tests unitarios** con `pytest` (14 tests: pivot, mapeo, estructura, calidad, rangos, fechas, regresión).
- **CI/CD** con GitHub Actions: corre los tests en cada push.
- **Configuración por variables de entorno** (`.env`), sin credenciales hardcodeadas.
- **Visualización**: gráfico de evolución del IPC embebido en este README.


---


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

## Agente de consulta con IA

El pipeline incluye un agente que recibe preguntas en lenguaje natural,
genera SQL contra `ANALITICdesa.TABLA_IPC_API`, lo ejecuta y devuelve
la respuesta interpretada.

**Flujo**: pregunta → Claude genera SQL → `ejecutar_sql` lo ejecuta →
resultado vuelve a Claude → respuesta en español.

**Ejemplo**:
```python
from agent.query_agent import preguntar
preguntar("¿Qué rubro tuvo la mayor variación mensual en octubre 2026?")
# → "Vivienda, agua, electricidad y otros combustibles, con 2.8%"


## CI/CD

El proyecto usa **GitHub Actions** para correr los tests automáticamente
en cada `push` a `main` y en cada `pull_request`.

El workflow está en `.github/workflows/tests.yml` y hace:

1. **Checkout** del repo.
2. **Setup** de Python 3.11.
3. **Instalación** de dependencias (`requirements.txt`).
4. **Ejecución** de `pytest -v`.

Si los tests pasan, el badge queda en verde. Si fallan, el badge queda en rojo
y GitHub muestra el detalle del error.

### ¿Por qué?

- **Detecta errores temprano**: si un cambio rompe la transformación o el cliente, te enterás antes de mergear.
- **Garantiza reproducibilidad**: corre en un entorno limpio (Ubuntu + Python 3.11), no en tu máquina.
- **Ahorra tiempo**: no tenés que correr los tests manualmente en cada cambio.





## Stack

- Python 3.11
- `requests`, `pandas`, `oracledb`, `python-dotenv`, `matplotlib`
- `pytest`
- Oracle Database
- GitHub Actions


## Cómo correrlo

1. **Registrarse en [api.indec.gob.ar](https://api.indec.gob.ar)** y obtener un token.
2. **Copiar `.env.example` a `.env`** y completar:
   - `INDEC_API_TOKEN`
   - `DB_USER`, `DB_PASS`, `DB_DSN`, `DB_LIB_DIR`
3. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt

