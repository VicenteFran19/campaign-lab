-- Una fila por escenario: tamaños y comparación simple tratados vs no tratados
SELECT
    a.escenario,
    count(*)                                                   AS clientes,
    sum(a.tratado::INTEGER)                                    AS tratados,
    avg(r.activa_90d::INTEGER) FILTER (WHERE a.tratado)        AS activacion_tratados,
    avg(r.activa_90d::INTEGER) FILTER (WHERE NOT a.tratado)    AS activacion_no_tratados,
    activacion_tratados - activacion_no_tratados               AS diferencia_simple,
    avg(r.opt_out::INTEGER) FILTER (WHERE a.tratado)           AS opt_out_tratados,
    avg(r.opt_out::INTEGER) FILTER (WHERE NOT a.tratado)       AS opt_out_no_tratados
FROM clean.asignaciones a
JOIN clean.resultados r USING (cliente_id, escenario)
GROUP BY a.escenario
ORDER BY a.escenario