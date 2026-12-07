# Campaign Lab

**Decide campañas bancarias con evidencia, no con intuición.**

🔗 **Web en vivo:** https://campaign-lab-seven.vercel.app
[![Tests](https://github.com/VicenteFran19/campaign-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/VicenteFran19/campaign-lab/actions/workflows/tests.yml)
[![Actualizar datos](https://github.com/VicenteFran19/campaign-lab/actions/workflows/actualizar-datos.yml/badge.svg)](https://github.com/VicenteFran19/campaign-lab/actions/workflows/actualizar-datos.yml)

Un banco lanza una campaña de tarjeta de crédito y el reporte dice **+14.7 puntos de activación**. El efecto real es de unos 2 puntos. Campaign Lab cuenta esa historia y muestra cómo se llega a la cifra correcta: diseñar el experimento, medirlo, corregir el sesgo cuando no hubo experimento y elegir a quién contactar.

Los datos de clientes son sintéticos (banco ficticio *Banco Andino*) y **el efecto real de la campaña es conocido**, así que cada método se valida contra la verdad. Las tasas de mercado sí son reales: se extraen de la SBS cada día hábil.

## Qué hay en la web

- **La historia:** de "el reporte dice +14.7" a "la verdad es otra", con animaciones que reaccionan al scroll.
- **El laboratorio:** un flujo guiado de cinco pasos (diseñar → medir → corregir → elegir → decidir) con calculadora de tamaño de muestra, simulador de *peeking*, comparador ingenuo vs. corregido y un slider de presupuesto con curvas de uplift.
- **Resumen con IA que no inventa cifras:** un LLM redacta la recomendación final y un verificador determinista comprueba cada número contra los datos antes de publicarlo.

## Resultados contra la verdad

| Pregunta | Método | Ingenuo | Estimado (IC 95%) | Verdad |
|---|---|---|---|---|
| A. ¿Funcionó la campaña? | A/B con 10% de control | — | +1.9 pts (1.1 a 2.7) | +2.2 pts ✓ |
| B. Piloto en Norte y Sur | Difference-in-Differences + event study | −0.17 trx/mes | +0.65 trx/mes (0.62 a 0.68) | +0.64 ✓ |
| C. Ejecutivos eligieron a dedo | Propensity score (IPW) | +14.7 pts | +2.8 pts (1.4 a 4.1) | +1.9 pts ✓ |
| D. SMS aleatorio empuja a aceptar | Variables instrumentales (2SLS) | +4.0 pts | +2.1 pts (0.9 a 3.3) | +2.6 pts ✓ |

- **Uplift:** el S-learner captura el **91%** del máximo posible de activaciones extra. El modelo clásico de respuesta captura el 64%, porque el 37% de su top son clientes que iban a activar igual.
- **Peeking:** revisar el A/B cada mañana sube los falsos positivos de **5.6% a 28.6%**.
- **Guardrails:** la campaña duplica el opt-out (1.1% → 2.2%) sin mover la mora.

## Arquitectura

```
Playwright (tasas SBS) ──┐
                         ├─> DuckDB raw → clean → gold ─> Análisis ─> JSON ─> Next.js en Vercel
Generador sintético ─────┘   + 15 reglas de calidad       A/B, causal,       (export estático)
                                                          uplift
                                                              │
                                              LLM redacta ─> verificador de cifras ─> resumen.json
                                                              (si falla: reintento o plantilla)

GitHub Actions: tests en cada PR · actualización diaria (scraping → pipeline → IA → build → publicar)
```

| Capa | Qué hace | Dónde |
|---|---|---|
| Ingesta | Playwright controla el formulario ASP.NET/Telerik de la SBS; el parser es una función pura probada con un HTML real | `ingestion/sbs.py` |
| Datos sintéticos | 100 mil clientes, 60 agencias, panel de 12 meses, resultados potenciales con efecto real conocido | `synthetic/generate.py`, `config.yaml` |
| Pipeline | Capas medallion en DuckDB con SQL versionado, deduplicación con `QUALIFY` y reglas de calidad que detienen el pipeline | `pipeline/` |
| Análisis | Poder y MDE, SRM, CUPED, DiD con efectos fijos y errores clusterizados, PSM/IPW, 2SLS, S/T/X-learners, Qini | `analysis/` |
| IA generativa | Hechos cerrados → LLM → verificador de cifras y palabras prohibidas → reintento con feedback → plantilla de respaldo | `narrative/` |
| Web | Next.js 16 con export estático, Recharts, animaciones con IntersectionObserver | `web/` |

### Por qué la IA no puede inventar cifras

1. Python calcula todos los números y arma una lista cerrada de **hechos**.
2. El LLM solo recibe esa lista y debe redactar con ella.
3. Un verificador extrae cada cifra del texto y la compara con los hechos. También rechaza promesas como "garantizado" o "sin riesgo".
4. Si algo no cuadra, el LLM reintenta y se le dice exactamente qué cifra falló. Si tras tres intentos sigue fallando, o la API no responde, se publica una plantilla determinista.

La web muestra qué modo se usó y marca cada cifra verificada.

## Escenarios

Misma población, cuatro formas de asignar la campaña:

| Escenario | Asignación | Método | Estimando |
|---|---|---|---|
| A. Experimento | Aleatoria, 10% control | A/B, poder, CUPED | ATE |
| B. Piloto por agencias | Regiones Norte y Sur desde el mes 9 | Difference-in-Differences | ATT |
| C. Ejecutivos | Elegidos por ingreso y score (sesgo) | Propensity score (PSM/IPW) | ATT |
| D. Recordatorio SMS | SMS aleatorio empuja a aceptar | Variables instrumentales | LATE |

Tipos de cliente escondidos en los datos: **persuadibles**, **seguros**, **causas perdidas**, **perros dormidos** y un grupo moderado.

## Cómo correrlo

```bash
pip install -r requirements.txt
python -m playwright install chromium

python -m synthetic.generate     # datos sintéticos (semilla fija)
python -m ingestion.sbs          # tasas del día; --fecha AAAA-MM-DD para otra fecha
python -m pipeline.run           # raw → clean → gold + calidad
python -m export.build_json      # análisis + resumen IA → web/public/data
python -m pytest -q              # 54 tests

cd web && npm install && npm run dev
```

Para el resumen con IA, copia `.env.example` como `.env` y completa `OPENAI_API_KEY` y `OPENAI_MODEL`. Sin clave, el proyecto funciona igual con la plantilla.

## Automatización

| Workflow | Cuándo | Qué hace |
|---|---|---|
| `tests.yml` | En cada PR y push a `main` | 54 tests de Python y compilación de la web |
| `actualizar-datos.yml` | Lunes a viernes, 8:17 a.m. de Lima | Scraping SBS → pipeline → análisis → resumen IA → build → commit. Vercel despliega solo |

Si cualquier paso falla, no se publica nada y la web conserva la última versión buena. El histórico de tasas vive en `historico/sbs/`, una partición por fecha de corte.

## Estado

- [x] Generador de datos sintéticos con efecto real conocido
- [x] Ingesta de tasas SBS con Playwright
- [x] Pipeline raw → clean → gold con calidad de datos
- [x] Diseño y análisis de A/B
- [x] Inferencia causal (DiD, propensity score, IV)
- [x] Uplift con meta-learners
- [x] Resumen con IA generativa y verificador de cifras
- [x] Web en Vercel con historia y laboratorio guiado
- [x] Actualización diaria con GitHub Actions

## Stack

Python · Playwright · BeautifulSoup · DuckDB · pandas · statsmodels · scikit-learn · LightGBM · OpenAI API · Next.js · React · Recharts · GitHub Actions · Vercel
