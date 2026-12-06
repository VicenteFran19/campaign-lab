-- Resultados a 90 días por cliente y escenario
SELECT
    cliente_id::INTEGER         AS cliente_id,
    escenario,
    activa_90d::BOOLEAN         AS activa_90d,
    facturacion_90d::DOUBLE     AS facturacion_90d,
    mora_30_90d::BOOLEAN        AS mora_30_90d,
    opt_out::BOOLEAN            AS opt_out
FROM read_parquet('{raw}/synthetic/resultados.parquet')