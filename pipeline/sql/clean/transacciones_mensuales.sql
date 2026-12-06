-- Panel mensual de transacciones
SELECT
    cliente_id::INTEGER            AS cliente_id,
    mes::INTEGER                   AS mes,
    n_transacciones::INTEGER       AS n_transacciones,
    monto_transacciones::DOUBLE    AS monto_transacciones
FROM read_parquet('{raw}/synthetic/transacciones_mensuales.parquet')