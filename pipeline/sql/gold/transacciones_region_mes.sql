-- Escenario B: promedio mensual de transacciones por región (insumo del gráfico de DiD)
SELECT
    c.region,
    c.region IN ('Norte', 'Sur')   AS region_piloto,
    t.mes,
    avg(t.n_transacciones)         AS transacciones_promedio,
    count(*)                       AS clientes
FROM clean.transacciones_mensuales t
JOIN clean.clientes c USING (cliente_id)
GROUP BY ALL
ORDER BY c.region, t.mes