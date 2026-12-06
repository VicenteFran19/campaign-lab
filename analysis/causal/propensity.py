"""Propensity score (escenario C: los ejecutivos eligen a quién enviar la campaña).

  1. Modelo de propensión: P(ser elegido | características), con regresión logística.
  2. Soporte común: que haya tratados y controles comparables.
  3. IPW (ATT): reponderar los controles para que se parezcan a los tratados.
  4. Matching 1:1: a cada tratado, el control con la propensión más parecida.
  5. Balance: diferencias estandarizadas antes y después del ajuste.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

COVARIABLES = ["log_ingreso", "score_riesgo", "edad", "antiguedad_meses", "n_productos", "usa_app",
               "seg_emprendedor", "seg_preferente"]


def cargar(datos: str | Path = "data/raw/synthetic", escenario: str = "C_ejecutivos") -> pd.DataFrame:
    d = Path(datos)
    cl = pd.read_parquet(d / "clientes.parquet")
    res = pd.read_parquet(d / "resultados.parquet").query("escenario == @escenario")
    asg = pd.read_parquet(d / "asignaciones.parquet").query("escenario == @escenario")
    df = cl.merge(asg[["cliente_id", "tratado"]], on="cliente_id").merge(
        res[["cliente_id", "activa_90d"]], on="cliente_id")
    df["log_ingreso"] = np.log(df.ingreso_mensual)
    df["usa_app"] = df.usa_app.astype(float)
    df["seg_emprendedor"] = (df.segmento == "emprendedor").astype(float)
    df["seg_preferente"] = (df.segmento == "preferente").astype(float)
    return df


def estimar_propension(df: pd.DataFrame) -> np.ndarray:
    X = sm.add_constant(df[COVARIABLES].astype(float))
    modelo = sm.Logit(df.tratado.astype(float), X).fit(disp=0)
    return modelo.predict(X).to_numpy()


def diferencia_estandarizada(df: pd.DataFrame, pesos: np.ndarray | None = None) -> pd.Series:
    """SMD por covariable: |media tratados - media controles| / desvío. Meta: < 0.1."""
    t = df.tratado.to_numpy()
    w = np.ones(len(df)) if pesos is None else pesos
    smd = {}
    for c in COVARIABLES:
        x = df[c].to_numpy(float)
        m_t = np.average(x[t], weights=w[t])
        m_c = np.average(x[~t], weights=w[~t])
        sd = np.sqrt((x[t].var() + x[~t].var()) / 2)
        smd[c] = abs(m_t - m_c) / sd
    return pd.Series(smd)


def att_ipw(df: pd.DataFrame, e: np.ndarray) -> dict:
    """ATT: los tratados pesan 1; cada control pesa e/(1-e) (se parece más a un tratado si e es alto)."""
    t = df.tratado.to_numpy()
    w = np.where(t, 1.0, e / (1 - e))
    X = sm.add_constant(pd.DataFrame({"tratado": t.astype(float)}, index=df.index))
    fit = sm.WLS(df.activa_90d.astype(float), X, weights=w).fit(cov_type="HC1")
    ic = fit.conf_int().loc["tratado"]
    return {"att": float(fit.params["tratado"]), "ic_inf": float(ic[0]), "ic_sup": float(ic[1]), "pesos": w}


def att_matching(df: pd.DataFrame, e: np.ndarray, caliper: float = 0.05) -> dict:
    """Matching 1:1 con reemplazo sobre el logit de la propensión, con caliper."""
    logit = np.log(e / (1 - e))
    t = df.tratado.to_numpy()
    y = df.activa_90d.to_numpy(float)
    lt, lc, yc = logit[t], logit[~t], y[~t]
    orden = np.argsort(lc)
    lc_ord, yc_ord = lc[orden], yc[orden]
    pos = np.clip(np.searchsorted(lc_ord, lt), 1, len(lc_ord) - 1)
    izq, der = lc_ord[pos - 1], lc_ord[pos]
    elegido = np.where(np.abs(lt - izq) <= np.abs(lt - der), pos - 1, pos)
    distancia = np.abs(lt - lc_ord[elegido])
    ok = distancia <= caliper * logit.std()
    att = float((y[t][ok] - yc_ord[elegido][ok]).mean())
    return {"att": att, "tratados_emparejados": float(ok.mean())}


def analizar(datos: str | Path = "data/raw/synthetic") -> dict:
    df = cargar(datos)
    e = estimar_propension(df)
    t = df.tratado.to_numpy()
    ipw = att_ipw(df, e)
    return {
        "diferencia_ingenua": float(df.activa_90d[t].mean() - df.activa_90d[~t].mean()),
        "ipw": {k: v for k, v in ipw.items() if k != "pesos"},
        "matching": att_matching(df, e),
        "soporte_comun": {"propension_min_tratados": float(e[t].min()),
                          "propension_max_controles": float(e[~t].max())},
        "balance_antes": diferencia_estandarizada(df).round(3).to_dict(),
        "balance_despues_ipw": diferencia_estandarizada(df, ipw["pesos"]).round(3).to_dict(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(analizar(), indent=2, ensure_ascii=False))