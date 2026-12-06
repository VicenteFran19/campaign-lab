"""Análisis del experimento A/B (escenario A).

Pasos, en el orden en que se hacen en la práctica:
  1. SRM: ¿la asignación salió como se diseñó? Si no, no se confía en nada más.
  2. Métrica principal: diferencia de proporciones con IC y p-valor.
  3. CUPED: misma comparación, con menos varianza gracias al historial pre-campaña.
  4. Guardrails: métricas que no deben empeorar (mora, opt-out).
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chisquare, norm


def chequeo_srm(n_control: int, n_trat: int, prop_control_esperada: float) -> dict:
    """Sample Ratio Mismatch: compara el reparto observado con el diseñado."""
    total = n_control + n_trat
    esperado = [total * prop_control_esperada, total * (1 - prop_control_esperada)]
    _, p = chisquare([n_control, n_trat], f_exp=esperado)
    return {"prop_control_observada": n_control / total, "p_valor": float(p), "ok": bool(p >= 0.001)}


def comparar_proporciones(x_c: int, n_c: int, x_t: int, n_t: int, alpha: float = 0.05) -> dict:
    """Diferencia tratamiento - control con IC (no agrupado) y prueba z (agrupada)."""
    p_c, p_t = x_c / n_c, x_t / n_t
    dif = p_t - p_c
    se = math.sqrt(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t)
    z_ic = norm.ppf(1 - alpha / 2)
    p_pool = (x_c + x_t) / (n_c + n_t)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n_c + 1 / n_t))
    z = dif / se_pool
    return {
        "control": p_c, "tratamiento": p_t, "diferencia": dif,
        "ic_inf": dif - z_ic * se, "ic_sup": dif + z_ic * se,
        "z": z, "p_valor": float(2 * (1 - norm.cdf(abs(z)))),
    }


def cuped(y: np.ndarray, x: np.ndarray, tratado: np.ndarray, alpha: float = 0.05) -> dict:
    """Diferencia de medias ajustada con una covariable pre-experimento (CUPED)."""
    theta = np.cov(y, x)[0, 1] / np.var(x, ddof=1)
    y_adj = y - theta * (x - x.mean())

    def dif_medias(v):
        a, b = v[tratado], v[~tratado]
        d = a.mean() - b.mean()
        se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
        return d, se

    d_raw, se_raw = dif_medias(y)
    d_adj, se_adj = dif_medias(y_adj)
    z_ic = norm.ppf(1 - alpha / 2)
    return {
        "theta": float(theta),
        "diferencia_sin_cuped": float(d_raw), "se_sin_cuped": se_raw,
        "diferencia_cuped": float(d_adj), "se_cuped": se_adj,
        "ic_inf": float(d_adj - z_ic * se_adj), "ic_sup": float(d_adj + z_ic * se_adj),
        "reduccion_varianza": 1 - (se_adj / se_raw) ** 2,
    }


def analizar(datos: str | Path = "data/raw/synthetic", escenario: str = "A_experimento",
             prop_control: float = 0.10, mes_inicio: int = 9) -> dict:
    d = Path(datos)
    res = pd.read_parquet(d / "resultados.parquet").query("escenario == @escenario")
    asg = pd.read_parquet(d / "asignaciones.parquet").query("escenario == @escenario")
    df = res.merge(asg[["cliente_id", "tratado"]], on="cliente_id")

    # covariable pre-campaña: monto transaccionado promedio en los meses previos
    panel = pd.read_parquet(d / "transacciones_mensuales.parquet")
    pre = panel[panel.mes < mes_inicio].groupby("cliente_id").monto_transacciones.mean().rename("monto_pre")
    df = df.merge(pre, on="cliente_id")
    x_pre = df.monto_pre.to_numpy(float)

    t = df.tratado.to_numpy()
    n_t, n_c = int(t.sum()), int((~t).sum())

    def prop(col):
        return comparar_proporciones(int(df.loc[~t, col].sum()), n_c, int(df.loc[t, col].sum()), n_t)

    return {
        "srm": chequeo_srm(n_c, n_t, prop_control),
        "activacion": prop("activa_90d"),
        "activacion_cuped": cuped(df.activa_90d.to_numpy(float), x_pre, t),
        "facturacion_cuped": cuped(df.facturacion_90d.to_numpy(float), x_pre, t),
        "guardrails": {"mora_30_90d": prop("mora_30_90d"), "opt_out": prop("opt_out")},
    }


if __name__ == "__main__":
    import json
    print(json.dumps(analizar(), indent=2, ensure_ascii=False))