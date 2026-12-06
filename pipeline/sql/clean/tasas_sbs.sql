-- Tasas SBS de todas las fechas descargadas. Si una fecha se extrajo más de una vez,
-- se queda la extracción más reciente (deduplicación por llave de negocio).
SELECT
    fecha_corte::DATE              AS fecha_corte,
    moneda,
    categoria,
    producto,
    banco,
    banco = 'Promedio'             AS es_promedio_sistema,
    tasa_anual_pct::DOUBLE         AS tasa_anual_pct,
    extraido_en::TIMESTAMPTZ       AS extraido_en
FROM read_parquet('{raw}/sbs/*/tasas.parquet', hive_partitioning = false)
WHERE tasa_anual_pct IS NOT NULL
QUALIFY row_number() OVER (
    PARTITION BY fecha_corte, moneda, categoria, producto, banco
    ORDER BY extraido_en DESC
) = 1