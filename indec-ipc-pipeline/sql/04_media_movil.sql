-- ============================================================
-- 04_media_movil.sql
-- Objetivo: Media móvil de 3 meses de la variación mensual
--           del IPC Nacional.
-- Concepto SQL: AVG() OVER (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
-- ============================================================

SELECT
    periodo,
    rubro,
    ROUND(var_im * 100, 2) AS var_im_pct,
    ROUND(AVG(var_im) OVER (
        PARTITION BY rubro
        ORDER BY periodo
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ) * 100, 2) AS media_movil_3m_pct
FROM ANALITICdesa.TABLA_IPC_API
WHERE rubro = 'IPC - Nacional'
  AND var_im IS NOT NULL
ORDER BY periodo