-- ============================================================
-- 06_estacionalidad.sql
-- Objetivo: Variación mensual promedio por rubro y mes
--           (estacionalidad).
-- Concepto SQL: CASE WHEN dentro de AVG (pivot manual)
-- ============================================================

SELECT
    rubro,
    ROUND(AVG(CASE WHEN mes = 1  THEN var_im END) * 100, 2) AS ene,
    ROUND(AVG(CASE WHEN mes = 2  THEN var_im END) * 100, 2) AS feb,
    ROUND(AVG(CASE WHEN mes = 3  THEN var_im END) * 100, 2) AS mar,
    ROUND(AVG(CASE WHEN mes = 4  THEN var_im END) * 100, 2) AS abr,
    ROUND(AVG(CASE WHEN mes = 5  THEN var_im END) * 100, 2) AS may,
    ROUND(AVG(CASE WHEN mes = 6  THEN var_im END) * 100, 2) AS jun,
    ROUND(AVG(CASE WHEN mes = 7  THEN var_im END) * 100, 2) AS jul,
    ROUND(AVG(CASE WHEN mes = 8  THEN var_im END) * 100, 2) AS ago,
    ROUND(AVG(CASE WHEN mes = 9  THEN var_im END) * 100, 2) AS sep,
    ROUND(AVG(CASE WHEN mes = 10 THEN var_im END) * 100, 2) AS oct,
    ROUND(AVG(CASE WHEN mes = 11 THEN var_im END) * 100, 2) AS nov,
    ROUND(AVG(CASE WHEN mes = 12 THEN var_im END) * 100, 2) AS dic
FROM ANALITICdesa.TABLA_IPC_API
WHERE var_im IS NOT NULL
GROUP BY rubro
ORDER BY rubro