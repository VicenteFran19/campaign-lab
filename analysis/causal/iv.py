"""Variables instrumentales (escenario D: SMS aleatorio que empuja a aceptar la oferta).

  Instrumento (Z): recibió el SMS (aleatorio).
  Tratamiento (D): aceptó la oferta (decisión del cliente, NO aleatoria).
  Resultado (Y): activó la tarjeta en 90 días.

  1. Comparación ingenua por D: sesgada, quien acepta ya era distinto.
  2. ITT: efecto de ENVIAR el SMS (comparación por Z).
  3. Primera etapa: cuánto sube la aceptación por el SMS (= proporción de compliers).
  4. LATE = ITT / primera etapa (Wald), y 2SLS con covariables y errores robustos.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

COVARIABLES = ["edad", "usa_app", "log_ingreso", "score_riesgo"]


def cargar(datos: str | Path = "data/raw/synthetic", escenario: str = "D_recordatorio_sms") -> pd.DataFrame:
    d = Path(datos)
    cl = pd.read_parquet(d / "clientes.parquet")
    res = pd.read_parquet(d / "resultados.parquet").query("escenario == @escenario")
    asg = pd.read_parquet(d / "asignaciones.parquet").query("escenario == @escenario")
    df = cl.merge(asg[["cliente_id", "tratado", "sms_enviado"]], on="cliente_id").merge(
        res[["cliente_id", "activa_90d"]], on="cliente_id")
    df["z"] = df.sms_enviado.astype(bool)
    df["usa_app"] = df.usa_app.astype(float)
    df["log_ingreso"] = np.log(df.ingreso_mensual)
    return df


def _dif(y: pd.Series, grupo: pd.Series) -> float:
    return float(y[grupo].mean() - y[~grupo].mean())


def wald(df: pd.DataFrame) -> dict:
    y = df.activa_90d.astype(float)
    itt = _dif(y, df.z)
    primera = _dif(df.tratado.astype(float), df.z)
    return {"itt": itt, "primera_etapa": primera, "late": itt / primera}


def tsls(df: pd.DataFrame, covariables: list[str] = COVARIABLES) -> dict:
    """2SLS: Y = a + b*D + X*g, instrumentando D con Z. Errores robustos (HC0)."""
    n = len(df)
    W = df[covariables].to_numpy(float)
    unos = np.ones((n, 1))
    X = np.hstack([unos, df[["tratado"]].to_numpy(float), W])   # regresores
    Z = np.hstack([unos, df[["z"]].to_numpy(float), W])         # instrumentos
    y = df.activa_90d.to_numpy(float)

    # primera etapa: D sobre Z y covariables
    coef_1, *_ = np.linalg.lstsq(Z, X[:, 1], rcond=None)
    d_hat = Z @ coef_1
    resid_1 = X[:, 1] - d_hat
    ZtZ_inv = np.linalg.inv(Z.T @ Z)
    var_1 = ZtZ_inv @ (Z.T * resid_1 ** 2) @ Z @ ZtZ_inv
    f_primera = float(coef_1[1] ** 2 / var_1[1, 1])

    # segunda etapa
    X_hat = X.copy()
    X_hat[:, 1] = d_hat
    beta, *_ = np.linalg.lstsq(X_hat, y, rcond=None)
    u = y - X @ beta                                            # residuos con D real, no con D estimado
    XhXh_inv = np.linalg.inv(X_hat.T @ X_hat)
    var = XhXh_inv @ (X_hat.T * u ** 2) @ X_hat @ XhXh_inv
    se = float(np.sqrt(var[1, 1]))
    z_ic = norm.ppf(0.975)
    return {"late": float(beta[1]), "se": se, "ic_inf": float(beta[1] - z_ic * se),
            "ic_sup": float(beta[1] + z_ic * se), "f_primera_etapa": f_primera}


def analizar(datos: str | Path = "data/raw/synthetic") -> dict:
    df = cargar(datos)
    y = df.activa_90d.astype(float)
    return {
        "comparacion_ingenua_por_aceptacion": _dif(y, df.tratado.astype(bool)),
        "wald": wald(df),
        "tsls": tsls(df),
        "aceptacion_sin_sms": float(df.tratado[~df.z].mean()),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(analizar(), indent=2, ensure_ascii=False))