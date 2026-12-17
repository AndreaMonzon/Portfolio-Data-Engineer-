
-- 01_ranking_rubros.sql
-- Objetivo: Top 3 rubros con mayor variación mensual en cada período.
-- Concepto SQL: ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...)

WITH ranked AS (
    SELECT
        rubro,
        periodo,
        var_im,
        ROW_NUMBER() OVER (
            PARTITION BY periodo
            ORDER BY var_im DESC
        ) AS rn
    FROM ANALITICdesa.TABLA_IPC_API
    WHERE rubro <> 'IPC - Nacional'
      AND var_im IS NOT NULL
)
SELECT
    periodo,
    rubro,
    ROUND(var_im * 100, 2) AS var_im_pct
FROM ranked
WHERE rn <= 3
ORDER BY periodo DESC, rn