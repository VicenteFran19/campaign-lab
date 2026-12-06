-- Clientes con tipos explícitos y un rango de edad para reportes
SELECT
    cliente_id::INTEGER        AS cliente_id,
    edad::INTEGER              AS edad,
    CASE
        WHEN edad < 30 THEN '18-29'
        WHEN edad < 45 THEN '30-44'
        WHEN edad < 60 THEN '45-59'
        ELSE '60+'
    END                        AS rango_edad,
    segmento,
    ingreso_mensual::DOUBLE    AS ingreso_mensual,
    antiguedad_meses::INTEGER  AS antiguedad_meses,
    n_productos::INTEGER       AS n_productos,
    score_riesgo::INTEGER      AS score_riesgo,
    usa_app::BOOLEAN           AS usa_app,
    agencia_id::INTEGER        AS agencia_id,
    region
FROM read_parquet('{raw}/synthetic/clientes.parquet')