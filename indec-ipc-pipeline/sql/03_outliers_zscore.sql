-- ============================================================
-- 03_outliers_zscore.sql
-- Objetivo: Detectar meses con variaciones atípicas (outliers)
--           por rubro, usando z-score.
-- Concepto SQL: CTE + STDDEV + NULLIF + JOIN
-- ============================================================

WITH stats AS (
    SELECT
        rubro,
        AVG(var_im)    AS media,
        STDDEV(var_im) AS desvio
    FROM ANALITICdesa.TABLA_IPC_API
    WHERE var_im IS NOT NULL
    GROUP BY rubro
)
SELECT
    t.rubro,
    t.periodo,
    ROUND(t.var_im * 100, 2) AS var_im_pct,
    ROUND((t.var_im - s.media) / NULLIF(s.desvio, 0), 2) AS zscore
FROM ANALITICdesa.TABLA_IPC_API t
JOIN stats s ON t.rubro = s.rubro
WHERE t.var_im IS NOT NULL
  AND ABS((t.var_im - s.media) / NULLIF(s.desvio, 0)) > 2
ORDER BY ABS((t.var_im - s.media) / NULLIF(s.desvio, 0)) DESC