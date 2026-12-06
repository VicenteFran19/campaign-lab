"""Tests del módulo de experimentos: fórmulas contra statsmodels y análisis contra la verdad."""

import pytest
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize, proportions_ztest

from analysis.experiments.ab_test import analizar, chequeo_srm, comparar_proporciones
from analysis.experiments.peeking import simular
from analysis.experiments.power import efecto_minimo_detectable, poder, tamano_muestra
from synthetic.generate import generar


# --- Diseño -----------------------------------------------------------------

def test_tamano_muestra_coincide_con_statsmodels():
    nuestro = tamano_muestra(0.18, 0.02)["n_control"]
    efecto = proportion_effectsize(0.20, 0.18)
    referencia = NormalIndPower().solve_power(efecto, alpha=0.05, power=0.80, ratio=1)
    assert nuestro == pytest.approx(referencia, rel=0.03)


def test_poder_del_tamano_calculado_es_80():
    n = tamano_muestra(0.18, 0.02)
    assert poder(0.18, 0.02, n["n_control"], n["n_tratamiento"]) == pytest.approx(0.80, abs=0.01)


def test_mde_cae_con_mas_muestra():
    assert efecto_minimo_detectable(0.18, 40_000, 40_000) < efecto_minimo_detectable(0.18, 10_000, 10_000)


# --- Análisis ---------------------------------------------------------------

def test_srm_detecta_reparto_roto():
    assert chequeo_srm(10_000, 90_000, 0.10)["ok"]
    assert not chequeo_srm(8_000, 92_000, 0.10)["ok"]


def test_prueba_z_coincide_con_statsmodels():
    r = comparar_proporciones(1_800, 10_000, 18_200, 90_000)
    _, p_ref = proportions_ztest([18_200, 1_800], [90_000, 10_000])
    assert r["p_valor"] == pytest.approx(p_ref, rel=1e-6)


@pytest.fixture(scope="module")
def analisis(tmp_path_factory):
    out = tmp_path_factory.mktemp("synthetic")
    verdad = generar("config.yaml", out)
    return analizar(out), verdad


def test_ic_contiene_el_efecto_real(analisis):
    r, verdad = analisis
    real = verdad["A_experimento"]["activacion"]
    assert r["activacion"]["ic_inf"] < real < r["activacion"]["ic_sup"]
    assert r["activacion"]["p_valor"] < 0.05


def test_cuped_reduce_varianza(analisis):
    r, _ = analisis
    assert r["facturacion_cuped"]["se_cuped"] < r["facturacion_cuped"]["se_sin_cuped"]
    assert r["facturacion_cuped"]["reduccion_varianza"] > 0.10


def test_guardrail_opt_out_se_dispara(analisis):
    r, _ = analisis
    assert r["guardrails"]["opt_out"]["p_valor"] < 0.001
    assert r["guardrails"]["mora_30_90d"]["p_valor"] > 0.05


# --- Peeking ----------------------------------------------------------------

def test_peeking_infla_falsos_positivos():
    r = simular(n_experimentos=1000)
    assert r["falsos_positivos_mirando_al_final"] == pytest.approx(0.05, abs=0.02)
    assert r["falsos_positivos_mirando_cada_dia"] > 3 * r["alpha_prometido"]