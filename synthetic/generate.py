"""Generador de datos sintéticos de Campaign Lab.

Crea una población de clientes del Banco Andino (ficticio) con resultados
potenciales conocidos, y 4 escenarios de asignación de la misma campaña:

  A. Experimento aleatorio (A/B)            -> ATE
  B. Piloto por regiones (panel mensual)    -> ATT con Difference-in-Differences
  C. Selección por ejecutivos (sesgada)     -> ATT con propensity score
  D. Recordatorio SMS aleatorio             -> LATE con variables instrumentales

La tabla `efectos_reales` y `verdad.json` guardan el efecto verdadero.
Ningún modelo debe leerlos: solo sirven para validar las estimaciones.

Uso:
    python -m synthetic.generate --config config.yaml --out data/raw/synthetic
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def zscore(x: np.ndarray) -> np.ndarray:
    return (x - x.mean()) / x.std()

# ---------------------------------------------------------------------------
# Población
# ---------------------------------------------------------------------------

def generar_agencias(cfg: dict, rng: np.random.Generator) -> pd.DataFrame:
    pob = cfg["poblacion"]
    regiones = list(pob["regiones"])
    pesos = np.array(list(pob["regiones"].values()))
    # al menos 3 agencias por región, el resto proporcional
    n = pob["n_agencias"]
    base = np.full(len(regiones), 3)
    extra = np.floor((n - base.sum()) * pesos).astype(int)
    extra[0] += n - base.sum() - extra.sum()
    conteo = base + extra
    filas = []
    aid = 1
    for region, k in zip(regiones, conteo):
        for _ in range(k):
            tipo = "urbana" if (region == "Lima" or rng.random() < 0.5) else "periferica"
            filas.append({"agencia_id": aid, "region": region, "tipo": tipo})
            aid += 1
    return pd.DataFrame(filas)


def generar_clientes(cfg: dict, agencias: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    pob = cfg["poblacion"]
    n = pob["n_clientes"]

    regiones = list(pob["regiones"])
    region = rng.choice(regiones, size=n, p=list(pob["regiones"].values()))
    agencia_id = np.empty(n, dtype=int)
    for r in regiones:
        mask = region == r
        ids = agencias.loc[agencias.region == r, "agencia_id"].to_numpy()
        agencia_id[mask] = rng.choice(ids, size=mask.sum())

    segmentos = list(pob["segmentos"])
    segmento = rng.choice(segmentos, size=n, p=list(pob["segmentos"].values()))
    mediana = np.array([pob["ingreso_mediano"][s] for s in segmento], dtype=float)
    ingreso = np.round(mediana * rng.lognormal(0.0, 0.35, size=n), 0)

    edad = np.clip(np.round(rng.normal(38, 12, size=n)), 18, 75).astype(int)
    antiguedad = np.clip(np.round(rng.exponential(48, size=n)), 1, 300).astype(int)
    n_productos = 1 + rng.poisson(1.3, size=n) + (segmento == "preferente").astype(int)

    score = rng.normal(620, 70, size=n) + 40 * zscore(np.log(ingreso)) + 0.15 * (antiguedad - 48)
    score = np.clip(np.round(score), 300, 900).astype(int)

    p_app = sigmoid(1.6 - 0.06 * (edad - 35) + 0.5 * (segmento == "preferente"))
    usa_app = rng.random(n) < p_app

    return pd.DataFrame({
        "cliente_id": np.arange(1, n + 1),
        "edad": edad,
        "segmento": segmento,
        "ingreso_mensual": ingreso,
        "antiguedad_meses": antiguedad,
        "n_productos": n_productos,
        "score_riesgo": score,
        "usa_app": usa_app,
        "agencia_id": agencia_id,
        "region": region,
    })



# ---------------------------------------------------------------------------
# Resultados potenciales (la "verdad")
# ---------------------------------------------------------------------------

def tipo_uplift(cl: pd.DataFrame) -> np.ndarray:
    """Clasifica a cada cliente en su tipo de respuesta a la campaña."""
    tipo = np.full(len(cl), "moderado", dtype=object)
    perdida = (~cl.usa_app) & (cl.edad > 55)
    seguro = cl.segmento == "preferente"
    persuadible = (cl.edad < 35) & cl.usa_app & (cl.n_productos <= 2)
    dormido = (cl.score_riesgo < 525) | (cl.n_productos >= 5)
    # el orden define la prioridad: lo último pisa a lo anterior
    tipo[perdida] = "causa_perdida"
    tipo[seguro] = "seguro"
    tipo[persuadible] = "persuadible"
    tipo[dormido] = "perro_dormido"
    return tipo


def resultados_potenciales(cfg: dict, cl: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    ef = cfg["efectos"]
    n = len(cl)
    tipo = tipo_uplift(cl)

    # probabilidad base de activar la tarjeta en 90 días sin campaña
    logit0 = (
        -2.3
        + 0.45 * np.log(cl.ingreso_mensual / 2500)
        + 0.6 * cl.usa_app
        - 0.02 * (cl.edad - 35)
        + 1.0 * (cl.segmento == "preferente")
        - 1.2 * (tipo == "causa_perdida")
    )
    p0 = sigmoid(logit0.to_numpy())
    tau = np.array([ef["activacion"][t] for t in tipo]) + rng.normal(0, 0.005, n)
    tau[tipo == "seguro"] = 0.0
    tau[tipo == "causa_perdida"] = 0.0
    p1 = np.clip(p0 + tau, 0.001, 0.999)
    tau = p1 - p0

    # resultados acoplados (misma uniforme): monotonía y efecto individual conocido
    u = rng.random(n)
    act0 = u < p0
    act1 = u < p1

    # facturación 90 días: solo si activa
    gasto = np.round(3 * 0.3 * cl.ingreso_mensual.to_numpy() * rng.lognormal(0, 0.6, n), 2)

    # guardrail opt-out
    p_opt0 = np.full(n, 0.01)
    p_opt1 = p_opt0 + ef["opt_out_base"] + ef["opt_out_perro_dormido"] * (tipo == "perro_dormido")
    u_opt = rng.random(n)

    # guardrail mora 30+ a 90 días, entre quienes activan
    p_mora0 = sigmoid(-3.0 - 0.012 * (cl.score_riesgo.to_numpy() - 620))
    p_mora1 = np.clip(p_mora0 + ef["mora_perro_dormido"] * (tipo == "perro_dormido"), 0, 1)
    u_mora = rng.random(n)

    # efecto en transacciones mensuales tras la campaña (escenario B)
    tau_trx = np.array([ef["transacciones_mes"][t] for t in tipo])

    return pd.DataFrame({
        "cliente_id": cl.cliente_id,
        "tipo_uplift": tipo,
        "p_activacion_0": p0,
        "p_activacion_1": p1,
        "tau_activacion": tau,
        "activa_0": act0,
        "activa_1": act1,
        "facturacion_si_activa": gasto,
        "opt_out_0": u_opt < p_opt0,
        "opt_out_1": u_opt < p_opt1,
        "mora_0": act0 & (u_mora < p_mora0),
        "mora_1": act1 & (u_mora < p_mora1),
        "tau_trx_mes": tau_trx,
    })



def observar(po: pd.DataFrame, tratado: np.ndarray) -> pd.DataFrame:
    """Aplica la asignación: cada cliente revela solo un resultado potencial."""
    t = tratado.astype(bool)
    activa = np.where(t, po.activa_1, po.activa_0)
    return pd.DataFrame({
        "cliente_id": po.cliente_id,
        "activa_90d": activa,
        "facturacion_90d": np.where(activa, po.facturacion_si_activa, 0.0),
        "mora_30_90d": np.where(t, po.mora_1, po.mora_0),
        "opt_out": np.where(t, po.opt_out_1, po.opt_out_0),
    })


# ---------------------------------------------------------------------------
# Panel de transacciones (base para CUPED y DiD)
# ---------------------------------------------------------------------------

def generar_panel(cfg: dict, cl: pd.DataFrame, po: pd.DataFrame,
                  tratado_b: np.ndarray, rng: np.random.Generator) -> pd.DataFrame:
    meses = cfg["panel"]["meses"]
    inicio = cfg["panel"]["mes_inicio_campana"]
    n = len(cl)

    lam_base = (6 + 4 * cl.usa_app + 2 * np.log(cl.ingreso_mensual / 2200)).clip(lower=1).to_numpy()
    lam_cliente = lam_base * rng.gamma(4, 0.25, n)  # heterogeneidad persistente
    efecto_region = {"Lima": 1.0, "Norte": -0.5, "Sur": -0.3, "Centro": -0.8, "Oriente": -1.2}
    off_region = cl.region.map(efecto_region).to_numpy()
    ticket = cl.ingreso_mensual.to_numpy() * 0.02

    filas = []
    for m in range(1, meses + 1):
        tendencia = 0.15 * m                      # tendencia común (tendencias paralelas)
        estacional = 1.5 if m == 12 else 0.0      # diciembre
        post = m >= inicio
        efecto = np.where(tratado_b & post, po.tau_trx_mes.to_numpy(), 0.0)
        lam = np.clip(lam_cliente + off_region + tendencia + estacional + efecto, 0.1, None)
        n_trx = rng.poisson(lam)
        monto = np.round(n_trx * ticket * rng.lognormal(0, 0.2, n), 2)
        filas.append(pd.DataFrame({
            "cliente_id": cl.cliente_id, "mes": m, "n_transacciones": n_trx, "monto_transacciones": monto,
        }))
    return pd.concat(filas, ignore_index=True)



# ---------------------------------------------------------------------------
# Escenarios
# ---------------------------------------------------------------------------

def asignar(cfg: dict, cl: pd.DataFrame, rng: np.random.Generator) -> dict[str, dict]:
    esc = cfg["escenarios"]
    n = len(cl)

    # A: aleatorio con 10% de control
    a = rng.random(n) >= esc["A_experimento"]["proporcion_control"]

    # B: regiones piloto
    b = cl.region.isin(esc["B_piloto_agencias"]["regiones_piloto"]).to_numpy()

    # C: selección por ejecutivos (confusión por ingreso, score y segmento)
    c_cfg = esc["C_ejecutivos"]
    logit_c = (c_cfg["intercepto"]
               + c_cfg["coef_log_ingreso_z"] * zscore(np.log(cl.ingreso_mensual.to_numpy()))
               + c_cfg["coef_score_z"] * zscore(cl.score_riesgo.to_numpy().astype(float))
               + c_cfg["coef_preferente"] * (cl.segmento == "preferente").to_numpy())
    propension_c = sigmoid(logit_c)
    c = rng.random(n) < propension_c

    # D: SMS aleatorio (instrumento) y aceptación de la oferta (tratamiento)
    d_cfg = esc["D_recordatorio_sms"]
    z = rng.random(n) < d_cfg["proporcion_sms"]
    p_complier = np.clip(d_cfg["complier_base"] + d_cfg["complier_app"] * cl.usa_app.to_numpy()
                         - 0.004 * (cl.edad.to_numpy() - 38), 0.02, 0.9)
    u = rng.random(n)
    always = u < d_cfg["always_taker"]
    complier = (~always) & (u < d_cfg["always_taker"] + p_complier)
    tipo_cumplimiento = np.where(always, "always_taker", np.where(complier, "complier", "never_taker"))
    d = always | (complier & z)

    return {
        "A_experimento": {"tratado": a},
        "B_piloto_agencias": {"tratado": b},
        "C_ejecutivos": {"tratado": c, "propension_real": propension_c},
        "D_recordatorio_sms": {"tratado": d, "instrumento": z, "tipo_cumplimiento": tipo_cumplimiento},
    }


def calcular_verdad(cfg: dict, po: pd.DataFrame, asign: dict) -> dict:
    tau = po.tau_activacion.to_numpy()
    meses_post = cfg["panel"]["meses"] - cfg["panel"]["mes_inicio_campana"] + 1
    t_b = asign["B_piloto_agencias"]["tratado"]
    t_c = asign["C_ejecutivos"]["tratado"]
    comp = asign["D_recordatorio_sms"]["tipo_cumplimiento"] == "complier"
    return {
        "activacion_ATE_poblacion": float(tau.mean()),
        "A_experimento": {"estimando": "ATE", "activacion": float(tau.mean())},
        "B_piloto_agencias": {
            "estimando": "ATT",
            "transacciones_mes": float(po.tau_trx_mes.to_numpy()[t_b].mean()),
            "meses_post": meses_post,
        },
        "C_ejecutivos": {"estimando": "ATT", "activacion": float(tau[t_c].mean())},
        "D_recordatorio_sms": {
            "estimando": "LATE",
            "activacion": float(tau[comp].mean()),
            "proporcion_compliers": float(comp.mean()),
        },
        "tipos_uplift": po.tipo_uplift.value_counts(normalize=True).round(4).to_dict(),
        "tau_por_tipo": po.groupby("tipo_uplift").tau_activacion.mean().round(4).to_dict(),
    }



# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def generar(config_path: str | Path, out_dir: str | Path) -> dict:
    cfg = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    rng = np.random.default_rng(cfg["seed"])
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    agencias = generar_agencias(cfg, rng)
    clientes = generar_clientes(cfg, agencias, rng)
    po = resultados_potenciales(cfg, clientes, rng)
    asign = asignar(cfg, clientes, rng)
    panel = generar_panel(cfg, clientes, po, asign["B_piloto_agencias"]["tratado"], rng)

    asignaciones, resultados = [], []
    for nombre, a in asign.items():
        df_a = pd.DataFrame({"cliente_id": clientes.cliente_id, "escenario": nombre,
                             "tratado": a["tratado"]})
        sms = a.get("instrumento")
        df_a["sms_enviado"] = pd.array(sms if sms is not None else [pd.NA] * len(df_a), dtype="boolean")
        asignaciones.append(df_a)
        if nombre != "B_piloto_agencias":  # B se mide en el panel mensual
            df_r = observar(po, a["tratado"])
            df_r.insert(1, "escenario", nombre)
            resultados.append(df_r)

    efectos_reales = po[["cliente_id", "tipo_uplift", "p_activacion_0", "p_activacion_1",
                         "tau_activacion", "tau_trx_mes"]].copy()
    efectos_reales["tipo_cumplimiento_D"] = asign["D_recordatorio_sms"]["tipo_cumplimiento"]
    efectos_reales["propension_real_C"] = asign["C_ejecutivos"]["propension_real"]

    agencias.to_parquet(out / "agencias.parquet", index=False)
    clientes.to_parquet(out / "clientes.parquet", index=False)
    panel.to_parquet(out / "transacciones_mensuales.parquet", index=False)
    pd.concat(asignaciones, ignore_index=True).to_parquet(out / "asignaciones.parquet", index=False)
    pd.concat(resultados, ignore_index=True).to_parquet(out / "resultados.parquet", index=False)

    verdad_dir = out / "_verdad"
    verdad_dir.mkdir(exist_ok=True)
    efectos_reales.to_parquet(verdad_dir / "efectos_reales.parquet", index=False)
    verdad = calcular_verdad(cfg, po, asign)
    (verdad_dir / "verdad.json").write_text(json.dumps(verdad, indent=2, ensure_ascii=False), encoding="utf-8")
    return verdad


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--out", default="data/raw/synthetic")
    args = parser.parse_args()
    verdad = generar(args.config, args.out)
    print(json.dumps(verdad, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()