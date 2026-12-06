"""Uplift (¿a quién enviarle la campaña?) con meta-learners sobre el experimento A.

  Modelo de respuesta (clásico): P(activa | x, recibió campaña). Elige a quien MÁS activa.
  Uplift: tau(x) = P(activa | x, campaña) - P(activa | x, sin campaña). Elige a quien la campaña
  le CAMBIA la decisión.

  S-learner: un modelo con el tratamiento como variable más.
  T-learner: un modelo por grupo; tau = diferencia de predicciones.
  X-learner: imputa efectos individuales y los modela; pondera con la propensión (aquí 0.9 fija).

Se usa el experimento aleatorio: para estimar uplift se necesita comparar grupos comparables.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor

FEATURES = ["edad", "log_ingreso", "antiguedad_meses", "n_productos", "score_riesgo", "usa_app",
            "seg_emprendedor", "seg_preferente"]
PARAMS = {"n_estimators": 200, "learning_rate": 0.03, "num_leaves": 7, "min_child_samples": 500,
          "subsample": 0.8, "subsample_freq": 1, "colsample_bytree": 0.8, "verbose": -1}


def cargar(datos: str | Path = "data/raw/synthetic", escenario: str = "A_experimento") -> pd.DataFrame:
    d = Path(datos)
    cl = pd.read_parquet(d / "clientes.parquet")
    res = pd.read_parquet(d / "resultados.parquet").query("escenario == @escenario")
    asg = pd.read_parquet(d / "asignaciones.parquet").query("escenario == @escenario")
    df = cl.merge(asg[["cliente_id", "tratado"]], on="cliente_id").merge(
        res[["cliente_id", "activa_90d", "opt_out"]], on="cliente_id")
    df["log_ingreso"] = np.log(df.ingreso_mensual)
    df["usa_app"] = df.usa_app.astype(float)
    df["seg_emprendedor"] = (df.segmento == "emprendedor").astype(float)
    df["seg_preferente"] = (df.segmento == "preferente").astype(float)
    return df


def dividir(df: pd.DataFrame, prop_test: float = 0.3, seed: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    test = rng.random(len(df)) < prop_test
    return df[~test].reset_index(drop=True), df[test].reset_index(drop=True)


def _clf(seed: int) -> LGBMClassifier:
    return LGBMClassifier(random_state=seed, **PARAMS)


def modelo_respuesta(train: pd.DataFrame, test: pd.DataFrame, seed: int = 0) -> np.ndarray:
    t = train[train.tratado]
    return _clf(seed).fit(t[FEATURES], t.activa_90d).predict_proba(test[FEATURES])[:, 1]


def s_learner(train: pd.DataFrame, test: pd.DataFrame, seed: int = 0) -> np.ndarray:
    X = train[FEATURES].assign(tratado=train.tratado.astype(float))
    m = _clf(seed).fit(X, train.activa_90d)
    p1 = m.predict_proba(test[FEATURES].assign(tratado=1.0))[:, 1]
    p0 = m.predict_proba(test[FEATURES].assign(tratado=0.0))[:, 1]
    return p1 - p0


def _t_modelos(train: pd.DataFrame, seed: int):
    t, c = train[train.tratado], train[~train.tratado]
    return _clf(seed).fit(t[FEATURES], t.activa_90d), _clf(seed).fit(c[FEATURES], c.activa_90d)


def t_learner(train: pd.DataFrame, test: pd.DataFrame, seed: int = 0) -> np.ndarray:
    m1, m0 = _t_modelos(train, seed)
    return m1.predict_proba(test[FEATURES])[:, 1] - m0.predict_proba(test[FEATURES])[:, 1]


def x_learner(train: pd.DataFrame, test: pd.DataFrame, seed: int = 0) -> np.ndarray:
    m1, m0 = _t_modelos(train, seed)
    t, c = train[train.tratado], train[~train.tratado]
    d1 = t.activa_90d - m0.predict_proba(t[FEATURES])[:, 1]   # efecto imputado en tratados
    d0 = m1.predict_proba(c[FEATURES])[:, 1] - c.activa_90d   # efecto imputado en controles
    tau1 = LGBMRegressor(random_state=seed, **PARAMS).fit(t[FEATURES], d1).predict(test[FEATURES])
    tau0 = LGBMRegressor(random_state=seed, **PARAMS).fit(c[FEATURES], d0).predict(test[FEATURES])
    g = train.tratado.mean()  # propensión (experimento: constante)
    return g * tau0 + (1 - g) * tau1


def curva_qini(score: np.ndarray, y: np.ndarray, t: np.ndarray, puntos: int = 21) -> pd.DataFrame:
    """Activaciones incrementales acumuladas al enviar la campaña al top-k% según el score."""
    orden = np.argsort(-score)
    y, t = y[orden].astype(float), t[orden].astype(bool)
    n_t, n_c = np.cumsum(t), np.cumsum(~t)
    y_t, y_c = np.cumsum(y * t), np.cumsum(y * ~t)
    with np.errstate(divide="ignore", invalid="ignore"):
        inc = np.where(n_c > 0, y_t - y_c * n_t / np.maximum(n_c, 1), 0.0)
    idx = np.clip((np.linspace(0, 1, puntos) * len(y)).astype(int) - 1, 0, len(y) - 1)
    frac = np.linspace(0, 1, puntos)
    inc_pts = np.where(frac == 0, 0.0, inc[idx])
    return pd.DataFrame({"fraccion": frac, "incremental": inc_pts})


def auuc(curva: pd.DataFrame) -> float:
    """Área bajo la curva Qini menos la de enviar al azar (normalizada a [0,1] en x)."""
    aleatorio = curva.fraccion * curva.incremental.iloc[-1]
    return float(np.trapezoid(curva.incremental - aleatorio, curva.fraccion))


def entrenar_todos(datos: str | Path = "data/raw/synthetic", seed: int = 0) -> tuple[pd.DataFrame, dict]:
    df = cargar(datos)
    train, test = dividir(df, seed=seed)
    scores = {
        "respuesta": modelo_respuesta(train, test, seed),
        "s_learner": s_learner(train, test, seed),
        "t_learner": t_learner(train, test, seed),
        "x_learner": x_learner(train, test, seed),
    }
    return test, scores


def validar_contra_verdad(test: pd.DataFrame, scores: dict, datos: str | Path = "data/raw/synthetic",
                          fraccion: float = 0.3) -> dict:
    """SOLO PARA VALIDAR: compara cada modelo con el efecto real (que en la vida real no existe).

    Para cada modelo: correlación con el efecto real, y activaciones incrementales esperadas si se
    envía la campaña al top-`fraccion` de clientes, como % de lo que lograría un oráculo perfecto.
    """
    verdad = pd.read_parquet(Path(datos) / "_verdad" / "efectos_reales.parquet",
                             columns=["cliente_id", "tau_activacion", "tipo_uplift"])
    v = test[["cliente_id"]].merge(verdad, on="cliente_id")
    tau = v.tau_activacion.to_numpy()
    k = int(fraccion * len(tau))
    oraculo = np.sort(tau)[::-1][:k].sum()
    salida = {"aleatorio": {"pct_del_oraculo": float(tau.mean() * k / oraculo)}}
    for nombre, s in scores.items():
        top = np.argsort(-s)[:k]
        salida[nombre] = {
            "correlacion_con_efecto_real": float(np.corrcoef(s, tau)[0, 1]),
            "pct_del_oraculo": float(tau[top].sum() / oraculo),
            "mezcla_top": v.tipo_uplift.iloc[top].value_counts(normalize=True).round(2).to_dict(),
        }
    return salida


def analizar(datos: str | Path = "data/raw/synthetic", seed: int = 0) -> dict:
    test, scores = entrenar_todos(datos, seed)
    y, t = test.activa_90d.to_numpy(), test.tratado.to_numpy()
    return {
        "auuc_observado": {nombre: auuc(curva_qini(s, y, t)) for nombre, s in scores.items()},
        "validacion_con_verdad": validar_contra_verdad(test, scores, datos),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(analizar(), indent=2, ensure_ascii=False))