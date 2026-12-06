# Campaign Lab

**Decide campañas bancarias con evidencia, no con intuición.**

Campaign Lab es un producto de datos que responde tres preguntas de negocio sobre una campaña de tarjeta de crédito del *Banco Andino* (banco ficticio):

1. **¿Cómo diseño el experimento?** Tamaño de muestra, poder estadístico, MDE y métricas guardrail.
2. **¿La campaña funcionó?** A/B testing y, cuando no hubo experimento, inferencia causal (Difference-in-Differences, propensity score, variables instrumentales).
3. **¿A quién se la envío?** Modelos de uplift (S/T/X-learners) y política de targeting.

Los datos son sintéticos y **el efecto real de la campaña es conocido**, así que cada método se valida contra la verdad.

## Arquitectura

```
Playwright (tasas SBS) ─┐
                        ├─> Pipeline Python + DuckDB ─> Análisis ─> JSON ─> Web Next.js (Vercel)
Generador sintético ────┘   raw → clean → features       A/B, causal,
                            + calidad de datos            uplift

GitHub Actions: scraping diario · pipeline · tests · E2E de la web con Playwright
```

## Escenarios

Misma población de 100 mil clientes, cuatro formas de asignar la campaña:

| Escenario | Asignación | Método | Estimando |
|---|---|---|---|
| A. Experimento | Aleatoria, 10% control | A/B, poder, CUPED | ATE |
| B. Piloto por agencias | Regiones Norte y Sur desde el mes 9 | Difference-in-Differences | ATT |
| C. Ejecutivos | Elegidos por ingreso y score (sesgo) | Propensity score (PSM/IPW) | ATT |
| D. Recordatorio SMS | SMS aleatorio empuja a aceptar | Variables instrumentales | LATE |

Tipos de cliente escondidos en los datos: **persuadibles**, **seguros**, **causas perdidas**, **perros dormidos** y un grupo moderado.

## Estado

- [x] Generador de datos sintéticos con efecto real conocido
- [ ] Ingesta de tasas SBS con Playwright
- [ ] Pipeline raw → clean → features con calidad de datos
- [x] Diseño y análisis de A/B (poder, MDE, SRM, CUPED, guardrails, peeking)
- [x] Inferencia causal (DiD con event study, propensity score IPW/matching, variables instrumentales 2SLS)
- [x] Uplift (S/T/X-learners, curva Qini, comparación con modelo de respuesta)
- [ ] Web en Vercel + tests E2E

## Uso

```bash
pip install -r requirements.txt
python -m synthetic.generate --config config.yaml --out data/raw/synthetic
pytest -v


python -m analysis.experiments.ab_test     # análisis del experimento
python -m analysis.experiments.peeking     # simulación de peeking
```


## Datos generados

| Archivo | Contenido |
|---|---|
| `clientes.parquet` | edad, segmento, ingreso, antigüedad, productos, score, uso de app, agencia, región |
| `agencias.parquet` | región y tipo de agencia |
| `transacciones_mensuales.parquet` | panel de 12 meses por cliente |
| `asignaciones.parquet` | tratamiento por escenario (y SMS en el escenario D) |
| `resultados.parquet` | activación, facturación, mora y opt-out a 90 días |
| `_verdad/` | efecto real por cliente y resumen. **Solo para validar, nunca como input de modelos** |

Todo es configurable en `config.yaml`.
