-- Tasas de tarjetas de crédito de consumo en soles, por banco y fecha, frente al promedio del sistema
WITH tarjetas AS (
    SELECT fecha_corte, banco, es_promedio_sistema, tasa_anual_pct
    FROM clean.tasas_sbs
    WHERE moneda = 'MN' AND categoria = 'Consumo' AND producto = 'Tarjetas de Crédito'
)
SELECT
    t.fecha_corte,
    t.banco,
    t.tasa_anual_pct,
    p.tasa_anual_pct                                   AS promedio_sistema,
    round(t.tasa_anual_pct - p.tasa_anual_pct, 2)      AS diferencia_vs_promedio,
    rank() OVER (PARTITION BY t.fecha_corte ORDER BY t.tasa_anual_pct) AS ranking_mas_barata
FROM tarjetas t
JOIN tarjetas p ON p.fecha_corte = t.fecha_corte AND p.es_promedio_sistema
WHERE NOT t.es_promedio_sistema
ORDER BY t.fecha_corte, ranking_mas_barata