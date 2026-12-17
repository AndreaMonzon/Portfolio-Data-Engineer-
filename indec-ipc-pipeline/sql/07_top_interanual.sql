-- ============================================================
-- 07_top_interanual.sql
-- Objetivo: Top rubros por variación interanual en el último período.
-- Concepto SQL: DENSE_RANK() OVER
-- ============================================================

WITH ultimo AS (
    SELECT MAX(periodo) AS periodo
    FROM ANALITICdesa.TABLA_IPC_API
)
SELECT
    rubro,
    ROUND(var_ia * 100, 2) AS var_ia_pct,
    DENSE_RANK() OVER (ORDER BY var_ia DESC) AS ranking
FROM ANALITICdesa.TABLA_IPC_API
WHERE periodo = (SELECT periodo FROM ultimo)
  AND var_ia IS NOT NULL
  AND rubro <> 'IPC - Nacional'
ORDER BY ranking