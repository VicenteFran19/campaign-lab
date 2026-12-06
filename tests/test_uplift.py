"""Tests del módulo de uplift: la curva Qini es correcta y el uplift supera al modelo de respuesta."""

import numpy as np
import pytest

from analysis.uplift.meta_learners import auuc, curva_qini, entrenar_todos, validar_contra_verdad
from synthetic.generate import generar


def test_curva_qini_caso_conocido():
    # 4 tratados (2 activan) y 4 controles (0 activan): el score perfecto pone primero a los que activan
    y = np.array([1, 1, 0, 0, 0, 0, 0, 0])
    t = np.array([1, 1, 1, 1, 0, 0, 0, 0], dtype=bool)
    score = np.array([8, 7, 6, 5, 4, 3, 2, 1], dtype=float)
    curva = curva_qini(score, y, t, puntos=5)
    assert curva.incremental.iloc[0] == 0
    assert curva.incremental.iloc[-1] == pytest.approx(2.0)  # 2 activaciones extra en total


def test_auuc_aleatorio_cerca_de_cero():
    rng = np.random.default_rng(0)
    n = 20_000
    t = rng.random(n) < 0.5
    y = (rng.random(n) < 0.2 + 0.05 * t).astype(int)
    curva = curva_qini(rng.random(n), y, t)
    total = curva.incremental.iloc[-1]
    # un score al azar no le gana a enviar al azar: área pequeña frente al total incremental
    assert abs(auuc(curva)) < 0.15 * total


@pytest.fixture(scope="module")
def validacion(tmp_path_factory):
    out = tmp_path_factory.mktemp("synthetic")
    generar("config.yaml", out)
    test, scores = entrenar_todos(out)
    return validar_contra_verdad(test, scores, out)


def test_s_learner_supera_a_respuesta_y_al_azar(validacion):
    v = validacion
    assert v["s_learner"]["pct_del_oraculo"] > v["respuesta"]["pct_del_oraculo"] + 0.15
    assert v["s_learner"]["pct_del_oraculo"] > v["aleatorio"]["pct_del_oraculo"] + 0.3
    assert v["s_learner"]["correlacion_con_efecto_real"] > 0.6


def test_modelo_de_respuesta_desperdicia_en_seguros(validacion):
    assert validacion["respuesta"]["mezcla_top"].get("seguro", 0) > 0.25
    assert validacion["s_learner"]["mezcla_top"].get("seguro", 0) < 0.10


def test_todos_los_uplift_superan_al_azar(validacion):
    for m in ("s_learner", "t_learner", "x_learner"):
        assert validacion[m]["pct_del_oraculo"] > validacion["aleatorio"]["pct_del_oraculo"]