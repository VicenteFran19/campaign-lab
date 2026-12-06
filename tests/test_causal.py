"""Tests del módulo causal: cada método recupera la verdad y corrige el sesgo ingenuo."""

import numpy as np
import pytest
from statsmodels.sandbox.regression.gmm import IV2SLS

from analysis.causal import did, iv, propensity
from synthetic.generate import generar


@pytest.fixture(scope="module")
def datos(tmp_path_factory):
    out = tmp_path_factory.mktemp("synthetic")
    verdad = generar("config.yaml", out)
    return out, verdad


# --- Difference-in-Differences ----------------------------------------------

@pytest.fixture(scope="module")
def panel(datos):
    return did.cargar_panel(datos[0])


def test_did_regresion_contiene_la_verdad(datos, panel):
    r = did.did_regresion(panel)
    real = datos[1]["B_piloto_agencias"]["transacciones_mes"]
    assert r["ic_inf"] < real < r["ic_sup"]


def test_did_2x2_igual_a_regresion(panel):
    assert did.did_2x2(panel)["did"] == pytest.approx(did.did_regresion(panel)["did"], abs=1e-6)


def test_comparacion_ingenua_engana(panel):
    assert did.did_2x2(panel)["comparacion_ingenua_post"] < 0


def test_event_study_sin_efecto_antes(panel):
    es = did.event_study(panel)
    antes = es[es.mes < 9].efecto
    despues = es[es.mes >= 9].efecto
    assert antes.abs().max() < 0.1
    assert despues.min() > 0.5


# --- Propensity score -------------------------------------------------------

def test_ipw_contiene_la_verdad_y_corrige_el_sesgo(datos):
    r = propensity.analizar(datos[0])
    real = datos[1]["C_ejecutivos"]["activacion"]
    assert r["ipw"]["ic_inf"] < real < r["ipw"]["ic_sup"]
    assert abs(r["ipw"]["att"] - real) < abs(r["diferencia_ingenua"] - real) / 5


def test_ipw_balancea_covariables(datos):
    r = propensity.analizar(datos[0])
    assert max(r["balance_antes"].values()) > 0.5
    assert max(r["balance_despues_ipw"].values()) < 0.1


def test_matching_mucho_mejor_que_ingenuo(datos):
    r = propensity.analizar(datos[0])
    real = datos[1]["C_ejecutivos"]["activacion"]
    assert abs(r["matching"]["att"] - real) < 0.025
    assert r["matching"]["tratados_emparejados"] > 0.95


# --- Variables instrumentales -----------------------------------------------

@pytest.fixture(scope="module")
def df_iv(datos):
    return iv.cargar(datos[0])


def test_tsls_contiene_la_verdad(datos, df_iv):
    r = iv.tsls(df_iv)
    assert r["ic_inf"] < datos[1]["D_recordatorio_sms"]["activacion"] < r["ic_sup"]
    assert r["f_primera_etapa"] > 10


def test_primera_etapa_estima_compliers(datos, df_iv):
    assert iv.wald(df_iv)["primera_etapa"] == pytest.approx(
        datos[1]["D_recordatorio_sms"]["proporcion_compliers"], abs=0.02)


def test_tsls_coincide_con_statsmodels(df_iv):
    nuestro = iv.tsls(df_iv)["late"]
    W = df_iv[iv.COVARIABLES].to_numpy(float)
    unos = np.ones((len(df_iv), 1))
    exog = np.hstack([unos, df_iv[["tratado"]].to_numpy(float), W])
    instr = np.hstack([unos, df_iv[["z"]].to_numpy(float), W])
    ref = IV2SLS(df_iv.activa_90d.to_numpy(float), exog, instr).fit().params[1]
    assert nuestro == pytest.approx(ref, rel=1e-6)