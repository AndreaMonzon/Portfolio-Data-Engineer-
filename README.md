# Portfolio de Ingeniería de Datos

Soy Andrea Monzón, Ingeniera de Datos con experiencia en el diseño de arquitecturas distribuidas, automatización de pipelines ETL y optimización avanzada de rendimiento en bases de datos relacionales orientadas a sistemas tributarios e impuestos.

Este repositorio centraliza casos de estudio y desarrollos de ingeniería de datos end-to-end enfocados en procesar grandes volúmenes de datos con máxima eficiencia, idempotencia y alta disponibilidad.

---

## Stack Tecnológico

| Categoría | Tecnologías |
|---|---|
| Lenguajes | Python (Pandas, Pytest, Requests), SQL, PL/SQL |
| Big Data & Procesamiento | Apache Spark (PySpark) |
| Orquestación & Infraestructura | Apache Airflow, Docker, Docker Compose |
| Bases de Datos | Oracle DB, SQL Server, DBLink |
| APIs & Integración | REST APIs, autenticación JWT, paginación, retry con backoff |
| IA & Agentes | Google Gemini (function calling), prompt engineering |
| CI/CD & Testing | GitHub Actions, Pytest |
| Herramientas & Entorno | Git, GitHub, VS Code, SQL Developer |

---

## Proyectos y Casos de Estudio Destacados

### 1. Pipeline ETL IPC INDEC con Análisis SQL Avanzado (`indec-ipc-pipeline/`)

**Descripción**: Pipeline ETL end-to-end que consume la API oficial del INDEC para obtener el Índice de Precios al Consumidor (IPC) de Argentina, lo transforma a formato tabular, lo carga en Oracle con MERGE (upsert) y lo analiza con SQL avanzado.

**Impacto & Métricas**:
- 14.096 filas crudas extraídas → 952 filas limpias cargadas en Oracle.
- 8 queries SQL de análisis con window functions, CTEs y self-joins.
- 14 tests unitarios (pivot, mapeo, estructura, calidad, rangos, fechas, regresión).
- CI/CD con GitHub Actions: tests automáticos en cada push.

**Decisiones Técnicas**:
- **Cliente API con auth JWT**: sesión con `requests.Session`, retry con backoff exponencial (429/5xx), paginación automática con `limit`/`offset`.
- **Transformación robusta**: pivot de formato largo a ancho, normalización de unidades (porcentaje → decimal), unificación de categorías con casing inconsistente (`NIVEL GENERAL` / `Nivel general` → `IPC - Nacional`), orden explícito de columnas para evitar inversión `var_im`/`var_ia`.
- **Carga idempotente a Oracle**: `MERGE` (upsert) con conversión explícita de `NaN` a `None` para evitar `DPI-1043: invalid number`.
- **Análisis SQL avanzado**: `ROW_NUMBER()`, `DENSE_RANK()`, `AVG() OVER (ROWS BETWEEN ...)`, CTEs, self-joins, `EXP(SUM(LN()))` para variación acumulada, `CASE WHEN` en `AVG` para estacionalidad, z-score con `STDDEV` y `NULLIF`.
- **Tests unitarios**: fixtures con datos de prueba (no llaman a la API real), 14 tests que cubren pivot, mapeo, estructura, calidad, rangos, fechas y regresión.
- **CI/CD**: GitHub Actions ejecuta `pytest -v` en cada push y pull request.

**Enlace:** [Ver proyecto indec-ipc-pipeline](indec-ipc-pipeline/README.md)

---

### 2. ETL Distribuido con Apache Spark (`casos-estudios/ETL_SPARK`)

**Descripción**: Pipeline de procesamiento masivo para el detalle de cuentas corrientes en administración tributaria. Reemplaza un proceso legacy basado en vistas Oracle por un procesamiento distribuido en PySpark.

**Impacto & Métricas**:
- Reducción del tiempo de carga de 4–6 horas a ~15 minutos sobre un volumen de 110+ millones de filas.

**Decisiones Técnicas**:
- **Lectura JDBC Paralela**: Particionamiento dinámico por columna de año (`ANIO`) y lectura por lotes configurable.
- **Transformaciones Complejas**: Clasificación analítica de obligaciones corrientes y no corrientes (`_es_corriente`) comparadas contra fechas de vencimiento.
- **Arquitectura Modular**: Separación estricta en `extract.py`, `transform.py` y `load.py` para testing modular.

**Enlace:** Ver proyecto ETL Spark

---

### 3. Orquestación ETL con Airflow & COMARB (`casos-estudios/ETL_Regimenes_COMARB`)

**Descripción**: Pipeline containerizado en Docker y orquestado con Apache Airflow para la extracción, parseo, normalización e ingesta en Oracle DB de archivos de recaudación posicionales y delimitados de la Comisión Arbitral (SIRCAR, SIFERE, SIRCREB).

**Impacto & Métricas**:
- Automatización total de 3 procesos manuales independientes, reduciendo el tiempo por cierre de 30–45 min a < 2 min desatendido.

**Decisiones Técnicas**:
- **Idempotencia por Hash (SHA-256)**: Prevención de duplicados mediante trazabilidad en JSON local antes del procesamiento.
- **Control de Flujo con Gatekeeper**: Validación de archivos de entrada con `AirflowSkipException` para evitar desperdicio de cómputo.
- **Importaciones Diferidas**: Carga diferida de paquetes pesados en las tareas del DAG para evitar latencias en el Scheduler de Airflow.

**Enlace:** Ver proyecto ETL COMARB

---

### 4. Ingesta Incremental & Refactorización Analítica SQL (`sql/`)

**Descripción**: Pipeline de ingesta incremental batcheada desde sistemas OLTP remotos vía DBLink, unificación de catálogos heterogéneos y refactorización analítica de declaraciones juradas e impuestos provinciales.

**Impacto & Métricas**:
- Reducción drástica del tiempo de procesamiento en tablas centrales de declaración jurada de 2 días a ~15 minutos.
- Reducción de la complejidad algorítmica de O(N²) a O(N log N) en cálculos comparativos históricos MoM (Month-over-Month) y YoY (Year-over-Year).

**Principios de Diseño & Logros Técnicos**:
- **Single-Pass Engine (Query Tuning)**: Eliminación de self-joins costosos y subconsultas correlacionadas escalares (`SELECT MAX(...)`) mediante CTEs y funciones analíticas de ventana (`ROW_NUMBER()`, `LAG()`).
- **Ingesta Vectorizada en PL/SQL**: Procesamiento masivo con `BULK COLLECT INTO` (con `LIMIT 100`) para minimizar el context switching entre los motores PL/SQL y SQL, acompañado de Batch Commit cada 100 registros para evitar la saturación del espacio en Undo/Redo Tablespace.
- **Data Quality & Fallback**: Unificación en cascada mediante `DECODE` para homogeneizar nomencladores impositivos (CUACM, NAECBA, NAES) y uso de `NULLIF(..., 0)` con `COUNT(*) OVER()` para prevenir excepciones de división por cero (`ORA-01476`).

**Enlace:** Ver scripts y lógica SQL

---

## Documentación Técnica

En la carpeta `docs/` encontrarás diagramas y detalles complementarios de la solución:

- `arquitectura.md`: Diagramas de flujo y topología de servicios.
- `DOCUMENTACION_TECNICA.md`: Especificaciones de los pipelines y esquemas de base de datos.
- `snippets.md`: Patrones reutilizables de extracción de API y ETL.

---

## Contacto

- **LinkedIn**: [linkedin.com/in/andrea-monzon-794222118](https://linkedin.com/in/andrea-monzon-794222118)
- **Email**: ticmonzonandrea@hotmail.com
- **Teléfono**: +54 9 379 506-2033
- **GitHub**: [@AndreaMonzon](https://github.com/AndreaMonzon)