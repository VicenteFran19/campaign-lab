"""Difference-in-Differences (escenario B: piloto en regiones Norte y Sur).

  1. DiD 2x2: la tabla de 4 promedios (antes/después x piloto/resto).
  2. DiD con regresión: efectos fijos de cliente y de mes, errores agrupados por agencia.
  3. Event study: el efecto mes a mes, para revisar tendencias paralelas antes de la campaña.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm


def cargar_panel(datos: str | Path = "data/raw/synthetic",
                 regiones_piloto: tuple[str, ...] = ("Norte", "Sur"), mes_inicio: int = 9) -> pd.DataFrame:
    d = Path(datos)
    panel = pd.read_parquet(d / "transacciones_mensuales.parquet")
    clientes = pd.read_parquet(d / "clientes.parquet", columns=["cliente_id", "region", "agencia_id"])
    df = panel.merge(clientes, on="cliente_id")
    df["piloto"] = df.region.isin(regiones_piloto)
    df["post"] = df.mes >= mes_inicio
    df["tratado_post"] = (df.piloto & df.post).astype(float)
    return df


def did_2x2(df: pd.DataFrame, y: str = "n_transacciones") -> dict:
    m = df.groupby(["piloto", "post"])[y].mean()
    cambio_piloto = m[True, True] - m[True, False]
    cambio_resto = m[False, True] - m[False, False]
    return {
        "piloto_antes": m[True, False], "piloto_despues": m[True, True],
        "resto_antes": m[False, False], "resto_despues": m[False, True],
        "cambio_piloto": cambio_piloto, "cambio_resto": cambio_resto,
        "did": cambio_piloto - cambio_resto,
        "comparacion_ingenua_post": m[True, True] - m[False, True],
    }


def _quitar_efecto_cliente(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Within transformation: resta la media de cada cliente (= efecto fijo de cliente)."""
    return df[cols] - df.groupby("cliente_id")[cols].transform("mean")


def _ols_agrupado(df: pd.DataFrame, y: str, x_cols: list[str]):
    X = _quitar_efecto_cliente(df, x_cols)
    Y = _quitar_efecto_cliente(df, [y])[y]
    return sm.OLS(Y, X).fit(cov_type="cluster", cov_kwds={"groups": df.agencia_id.to_numpy()})


def did_regresion(df: pd.DataFrame, y: str = "n_transacciones") -> dict:
    meses = pd.get_dummies(df.mes, prefix="mes", drop_first=True, dtype=float)
    datos = pd.concat([df[["cliente_id", "agencia_id", y, "tratado_post"]], meses], axis=1)
    fit = _ols_agrupado(datos, y, ["tratado_post", *meses.columns])
    ic = fit.conf_int().loc["tratado_post"]
    return {"did": float(fit.params["tratado_post"]), "se": float(fit.bse["tratado_post"]),
            "ic_inf": float(ic[0]), "ic_sup": float(ic[1]), "p_valor": float(fit.pvalues["tratado_post"])}


def event_study(df: pd.DataFrame, y: str = "n_transacciones", mes_ref: int = 8) -> pd.DataFrame:
    meses = pd.get_dummies(df.mes, prefix="mes", drop_first=True, dtype=float)
    inter = {}
    for m in sorted(df.mes.unique()):
        if m != mes_ref:
            inter[f"piloto_x_mes_{m}"] = ((df.mes == m) & df.piloto).astype(float)
    inter = pd.DataFrame(inter, index=df.index)
    datos = pd.concat([df[["cliente_id", "agencia_id", y]], meses, inter], axis=1)
    fit = _ols_agrupado(datos, y, [*meses.columns, *inter.columns])
    ic = fit.conf_int()
    filas = [{"mes": mes_ref, "efecto": 0.0, "ic_inf": 0.0, "ic_sup": 0.0}]
    for c in inter.columns:
        filas.append({"mes": int(c.rsplit("_", 1)[1]), "efecto": float(fit.params[c]),
                      "ic_inf": float(ic.loc[c, 0]), "ic_sup": float(ic.loc[c, 1])})
    return pd.DataFrame(filas).sort_values("mes").reset_index(drop=True)


if __name__ == "__main__":
    import json
    panel = cargar_panel()
    print("DiD 2x2:", json.dumps({k: round(float(v), 3) for k, v in did_2x2(panel).items()}, indent=2))
    print("DiD regresión:", json.dumps({k: round(v, 4) for k, v in did_regresion(panel).items()}, indent=2))
    print("Event study:\n", event_study(panel).round(3).to_string(index=False))