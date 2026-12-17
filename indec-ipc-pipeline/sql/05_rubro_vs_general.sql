-- ============================================================
-- 05_rubro_vs_general.sql
-- Objetivo: Comparar la variación mensual de cada rubro
--           contra el nivel general (IPC - Nacional).
-- Concepto SQL: Self-join
-- ============================================================

SELECT
    t.periodo,
    t.rubro,
    ROUND(t.var_im * 100, 2) AS var_rubro_pct,
    ROUND(g.var_im * 100, 2) AS var_general_pct,
    ROUND((t.var_im - g.var_im) * 100, 2) AS diferencia_pp
FROM ANALITICdesa.TABLA_IPC_API t
JOIN ANALITICdesa.TABLA_IPC_API g
  ON t.periodo = g.periodo
 AND g.rubro = 'IPC - Nacional'
WHERE t.rubro <> 'IPC - Nacional'
  AND t.var_im IS NOT NULL
  AND g.var_im IS NOT NULL
ORDER BY t.periodo DESC, diferencia_pp DESC