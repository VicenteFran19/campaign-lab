"""Reglas de calidad de datos. Cada regla es una consulta que cuenta filas que la ROMPEN.

Si el conteo es 0, la regla pasa. Si no, el pipeline se detiene: es mejor no publicar
que publicar datos malos.
"""

CHECKS = {
    "clean": {
        "clientes: cliente_id único":
            "SELECT count(*) - count(DISTINCT cliente_id) FROM clean.clientes",
        "clientes: sin nulos en campos clave":
            "SELECT count(*) FROM clean.clientes WHERE cliente_id IS NULL OR segmento IS NULL "
            "OR region IS NULL OR ingreso_mensual IS NULL",
        "clientes: edad entre 18 y 75":
            "SELECT count(*) FROM clean.clientes WHERE edad NOT BETWEEN 18 AND 75",
        "clientes: score entre 300 y 900":
            "SELECT count(*) FROM clean.clientes WHERE score_riesgo NOT BETWEEN 300 AND 900",
        "asignaciones: una fila por cliente y escenario":
            "SELECT count(*) FROM (SELECT cliente_id, escenario FROM clean.asignaciones "
            "GROUP BY ALL HAVING count(*) > 1)",
        "asignaciones: todo cliente existe":
            "SELECT count(*) FROM clean.asignaciones a ANTI JOIN clean.clientes c USING (cliente_id)",
        "resultados: sin activación no hay facturación":
            "SELECT count(*) FROM clean.resultados WHERE NOT activa_90d AND facturacion_90d <> 0",
        "resultados: facturación no negativa":
            "SELECT count(*) FROM clean.resultados WHERE facturacion_90d < 0",
        "transacciones: 12 meses por cliente":
            "SELECT count(*) FROM (SELECT cliente_id FROM clean.transacciones_mensuales "
            "GROUP BY cliente_id HAVING count(DISTINCT mes) <> 12)",
        "tasas_sbs: hay al menos una fecha":
            "SELECT CASE WHEN count(*) = 0 THEN 1 ELSE 0 END FROM clean.tasas_sbs",
        "tasas_sbs: tasa entre 0% y 200%":
            "SELECT count(*) FROM clean.tasas_sbs WHERE tasa_anual_pct NOT BETWEEN 0 AND 200",
        "tasas_sbs: llave única":
            "SELECT count(*) FROM (SELECT 1 FROM clean.tasas_sbs "
            "GROUP BY fecha_corte, moneda, categoria, producto, banco HAVING count(*) > 1)",
    },
        "gold": {
        "resumen_escenarios: 3 escenarios con resultados":
            "SELECT abs(count(*) - 3) FROM gold.resumen_escenarios",
        "mercado_tarjetas: cada fecha tiene promedio del sistema":
            "SELECT count(*) FROM gold.mercado_tarjetas WHERE promedio_sistema IS NULL",
        "transacciones_region_mes: 5 regiones x 12 meses":
            "SELECT abs(count(*) - 60) FROM gold.transacciones_region_mes",
    },
}