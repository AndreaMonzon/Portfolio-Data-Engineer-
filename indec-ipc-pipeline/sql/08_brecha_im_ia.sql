-- ============================================================
-- 08_brecha_im_ia.sql
-- Objetivo: Comparar la variación mensual promedio contra la
--           interanual promedio por rubro (brecha).
-- Concepto SQL: Agregaciones múltiples y diferencia entre columnas.
-- ============================================================

SELECT
    rubro,
    ROUND(AVG(var_im) * 100, 2) AS var_im_prom_pct,
    ROUND(AVG(var_ia) * 100, 2) AS var_ia_prom_pct,
    ROUND(AVG(var_ia - var_im) * 100, 2) AS brecha_pp
FROM ANALITICdesa.TABLA_IPC_API
WHERE var_im IS NOT NULL
  AND var_ia IS NOT NULL
GROUP BY rubro
ORDER BY brecha_pp DESC