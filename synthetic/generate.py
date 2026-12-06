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