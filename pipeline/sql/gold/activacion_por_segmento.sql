-- Experimento A: efecto observado por segmento, edad y uso de app (insumo para la web)
SELECT
    c.segmento,
    c.rango_edad,
    c.usa_app,
    count(*)                                                   AS clientes,
    avg(r.activa_90d::INTEGER) FILTER (WHERE a.tratado)        AS activacion_campana,
    avg(r.activa_90d::INTEGER) FILTER (WHERE NOT a.tratado)    AS activacion_control,
    activacion_campana - activacion_control                    AS efecto_observado,
    count(*) FILTER (WHERE NOT a.tratado)                      AS clientes_control
FROM clean.asignaciones a
JOIN clean.resultados r USING (cliente_id, escenario)
JOIN clean.clientes c USING (cliente_id)
WHERE a.escenario = 'A_experimento'
GROUP BY ALL
ORDER BY efecto_observado DESC