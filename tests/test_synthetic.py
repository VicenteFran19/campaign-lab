"""Tests del generador: estructura de los datos y que la verdad sea recuperable."""

import numpy as np
import pandas as pd
import pytest

from synthetic.generate import generar


@pytest.fixture(scope="session")
def datos(tmp_path_factory):
    out = tmp_path_factory.mktemp("synthetic")
    verdad = generar("config.yaml", out)
    leer = lambda n: pd.read_parquet(out / f"{n}.parquet")
    return {
        "verdad": verdad,
        "clientes": leer("clientes"),
        "asignaciones": leer("asignaciones"),
        "resultados": leer("resultados"),
        "panel": leer("transacciones_mensuales"),
        "out": out,
    }


def test_tamanos(datos):
    n = len(datos["clientes"])
    assert n == 100_000
    assert datos["clientes"].cliente_id.is_unique
    assert len(datos["asignaciones"]) == 4 * n
    assert len(datos["panel"]) == 12 * n


def test_reproducible(tmp_path):
    v1 = generar("config.yaml", tmp_path / "a")
    v2 = generar("config.yaml", tmp_path / "b")
    assert v1 == v2


def test_verdad_no_esta_en_tablas_de_trabajo(datos):
    prohibidas = {"tau_activacion", "tipo_uplift", "p_activacion_0", "p_activacion_1"}
    for tabla in ("clientes", "asignaciones", "resultados", "panel"):
        assert not prohibidas & set(datos[tabla].columns)
    assert (datos["out"] / "_verdad" / "verdad.json").exists()


def test_experimento_balanceado(datos):
    a = datos["asignaciones"].query("escenario == 'A_experimento'")
    cl = datos["clientes"].merge(a, on="cliente_id")
    assert cl.tratado.mean() == pytest.approx(0.90, abs=0.01)
    medias = cl.groupby("tratado")[["edad", "ingreso_mensual", "score_riesgo"]].mean()
    # aleatorización: diferencias estandarizadas pequeñas
    for col in medias.columns:
        dif = abs(medias.loc[True, col] - medias.loc[False, col]) / cl[col].std()
        assert dif < 0.05


def _resultados(datos, escenario):
    r = datos["resultados"].query("escenario == @escenario")
    a = datos["asignaciones"].query("escenario == @escenario")
    return r.merge(a, on=["cliente_id", "escenario"])


def test_ab_recupera_ate(datos):
    g = _resultados(datos, "A_experimento")
    est = g[g.tratado].activa_90d.mean() - g[~g.tratado].activa_90d.mean()
    assert est == pytest.approx(datos["verdad"]["A_experimento"]["activacion"], abs=0.012)


def test_seleccion_sesgada_infla_la_diferencia_ingenua(datos):
    g = _resultados(datos, "C_ejecutivos")
    ingenua = g[g.tratado].activa_90d.mean() - g[~g.tratado].activa_90d.mean()
    assert ingenua > 3 * datos["verdad"]["C_ejecutivos"]["activacion"]


def test_wald_recupera_late(datos):
    g = _resultados(datos, "D_recordatorio_sms")
    z = g.sms_enviado.astype(bool)
    itt = g[z].activa_90d.mean() - g[~z].activa_90d.mean()
    primera_etapa = g[z].tratado.mean() - g[~z].tratado.mean()
    assert primera_etapa > 0.2
    assert itt / primera_etapa == pytest.approx(datos["verdad"]["D_recordatorio_sms"]["activacion"], abs=0.015)


def test_did_recupera_att(datos):
    p = datos["panel"].merge(datos["clientes"][["cliente_id", "region"]], on="cliente_id")
    piloto = p.region.isin(["Norte", "Sur"])
    post = p.mes >= 9
    m = p.groupby([piloto, post]).n_transacciones.mean()
    did = (m[True, True] - m[True, False]) - (m[False, True] - m[False, False])
    assert did == pytest.approx(datos["verdad"]["B_piloto_agencias"]["transacciones_mes"], abs=0.08)


def test_tendencias_paralelas_pre(datos):
    p = datos["panel"].merge(datos["clientes"][["cliente_id", "region"]], on="cliente_id")
    p = p[p.mes < 9]
    serie = p.groupby([p.region.isin(["Norte", "Sur"]), "mes"]).n_transacciones.mean().unstack(0)
    brecha = serie[True] - serie[False]
    assert np.ptp(brecha) < 0.15