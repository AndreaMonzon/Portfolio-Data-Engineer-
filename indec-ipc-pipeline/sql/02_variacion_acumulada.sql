-- ============================================================
-- 02_variacion_acumulada.sql
-- Objetivo: Variación acumulada anual por rubro.
-- Concepto SQL: EXP(SUM(LN(1 + var_im))) - 1
-- ============================================================

SELECT
    rubro,
    anio,
    COUNT(*) AS meses,
    ROUND((EXP(SUM(LN(1 + var_im))) - 1) * 100, 2) AS var_acum_pct
FROM ANALITICdesa.TABLA_IPC_API
WHERE var_im IS NOT NULL
  AND var_im > -1
GROUP BY rubro, anio
ORDER BY rubro, anio