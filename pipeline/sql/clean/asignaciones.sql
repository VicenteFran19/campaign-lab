-- Quién recibió la campaña en cada escenario
SELECT
    cliente_id::INTEGER   AS cliente_id,
    escenario,
    tratado::BOOLEAN      AS tratado,
    sms_enviado::BOOLEAN  AS sms_enviado
FROM read_parquet('{raw}/synthetic/asignaciones.parquet')