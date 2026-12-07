"""Exporta los resultados a JSON livianos para la web (Next.js los lee como archivos estáticos).

La web no corre Python ni modelos: solo muestra estos JSON. Así el sitio es gratis, rápido
y nunca se cae por un cálculo pesado.

Uso:
    python -m export.build_json
"""

from __future__ import annotations

import json
import math
from datetime import date, datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from analysis.causal import did, iv, propensity
from analysis.experiments import ab_test
from analysis.experiments.peeking import simular
from analysis.uplift.meta_learners import curva_qini, entrenar_todos, validar_contra_verdad
from narrative.generar import generar as generar_resumen

SALIDA = Path("web/public/data")


def _limpio(obj):
    """Convierte tipos de numpy/pandas/fechas a JSON estándar y redondea floats."""
    if isinstance(obj, dict):
        return {str(k): _limpio(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_limpio(v) for v in obj]
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        return None if math.isnan(obj) else round(float(obj), 5)
    if isinstance(obj, (date, datetime, pd.Timestamp)):
        return obj.isoformat()[:10]
    return obj


def _escribir(nombre: str, contenido) -> None:
    ruta = SALIDA / f"{nombre}.json"
    ruta.write_text(json.dumps(_limpio(contenido), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {ruta} ({ruta.stat().st_size / 1024:.1f} KB)")


def _tabla(con, sql: str) -> list[dict]:
    return con.execute(sql).df().to_dict(orient="records")


def curvas_esperadas(test: pd.DataFrame, scores: dict, datos: str | Path, puntos: int = 101,
                     escala: int = 100_000) -> dict:
    """Activaciones extra ESPERADAS (con el efecto real conocido) al contactar al top-k% de cada modelo.

    Se escala a una cartera de `escala` clientes para que el número sea fácil de leer en la web.
    Solo existe porque el efecto real es conocido: es la vitrina, no un insumo de ningún modelo.
    """
    verdad = pd.read_parquet(Path(datos) / "_verdad" / "efectos_reales.parquet",
                             columns=["cliente_id", "tau_activacion"])
    tau = test[["cliente_id"]].merge(verdad, on="cliente_id").tau_activacion.to_numpy()
    factor = escala / len(tau)
    fracciones = np.linspace(0, 1, puntos)
    idx = (fracciones * len(tau)).astype(int)

    def curva(orden):
        acumulado = np.concatenate([[0.0], np.cumsum(tau[orden])])
        return (acumulado[idx] * factor).round(1).tolist()

    salida = {"fraccion": fracciones.round(2).tolist(),
              "aleatorio": (fracciones * tau.sum() * factor).round(1).tolist(),
              "oraculo": curva(np.argsort(-tau))}
    for nombre, s in scores.items():
        salida[nombre] = curva(np.argsort(-s))
    return salida


def construir(datos: str | Path = "data/raw/synthetic",
              db: str | Path = "data/warehouse/campaign_lab.duckdb") -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    verdad = json.loads((Path(datos) / "_verdad" / "verdad.json").read_text(encoding="utf-8"))

    with duckdb.connect(str(db), read_only=True) as con:
        _escribir("mercado_tarjetas", _tabla(con, "SELECT * FROM gold.mercado_tarjetas"))
        _escribir("segmentos", _tabla(con, "SELECT * FROM gold.activacion_por_segmento"))
        _escribir("transacciones_region_mes", _tabla(con, "SELECT * FROM gold.transacciones_region_mes"))
        _escribir("resumen_escenarios", _tabla(con, "SELECT * FROM gold.resumen_escenarios"))

    _escribir("experimento", {**ab_test.analizar(datos), "peeking": simular()})

    panel = did.cargar_panel(datos)
    _escribir("causal", {
        "did": {"dos_por_dos": did.did_2x2(panel), "regresion": did.did_regresion(panel),
                "event_study": did.event_study(panel).to_dict(orient="records"),
                "verdad": verdad["B_piloto_agencias"]["transacciones_mes"]},
        "propensity": {**propensity.analizar(datos), "verdad": verdad["C_ejecutivos"]["activacion"]},
        "iv": {**iv.analizar(datos), "verdad": verdad["D_recordatorio_sms"]["activacion"]},
    })

    test, scores = entrenar_todos(datos)
    y, t = test.activa_90d.to_numpy(), test.tratado.to_numpy()
    _escribir("uplift", {
        "curvas_qini": {m: curva_qini(s, y, t).to_dict(orient="records") for m, s in scores.items()},
        "validacion": validar_contra_verdad(test, scores, datos),
        "curvas_esperadas": curvas_esperadas(test, scores, datos),
        "clientes_test": len(test),
    })

    _escribir("resumen", generar_resumen(SALIDA))  # LLM + verificador, o plantilla si no hay clave

    _escribir("meta", {"generado_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       "verdad": verdad})


if __name__ == "__main__":
    try:
        from dotenv import load_dotenv
        load_dotenv()  # OPENAI_API_KEY y OPENAI_MODEL desde .env, si existe
    except ImportError:
        pass
    construir()
