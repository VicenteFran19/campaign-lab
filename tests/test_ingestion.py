"""Tests del parser de la SBS con una página guardada (fixture): no necesitan navegador ni internet."""

from datetime import date
from pathlib import Path

import pytest

from ingestion.sbs import _a_numero, fecha_corte, guardar, parsear

FIXTURE = Path(__file__).parent / "fixtures" / "sbs_tasas_bancos.html"


@pytest.fixture(scope="module")
def html():
    return FIXTURE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def df(html):
    return parsear(html)


def test_fecha_de_corte(html):
    assert fecha_corte(html) == date(2026, 12, 4)


def test_estructura(df):
    assert set(df.moneda) == {"MN", "ME"}
    assert df.categoria.nunique() == 7
    assert {"BBVA", "Crédito", "Interbank", "Scotiabank", "Promedio"} <= set(df.banco)
    assert not df.duplicated(["moneda", "categoria", "producto", "banco"]).any()


def test_valores_conocidos(df):
    def tasa(categoria, producto, banco):
        fila = df.query("moneda == 'MN' and categoria == @categoria and producto == @producto and banco == @banco")
        return fila.tasa_anual_pct.iloc[0]

    assert tasa("Corporativos", "Total categoría", "BBVA") == 5.00
    assert tasa("Corporativos", "Descuentos", "BBVA") == 5.71
    assert tasa("Consumo", "Tarjetas de Crédito", "BBVA") == 78.73
    assert tasa("Consumo", "Tarjetas de Crédito", "Promedio") == 74.99


def test_guion_es_vacio_no_cero(df):
    citi = df.query("moneda == 'MN' and categoria == 'Consumo' and producto == 'Tarjetas de Crédito' "
                    "and banco == 'Citibank'")
    assert citi.tasa_anual_pct.isna().all()


def test_a_numero():
    assert _a_numero(" 12.30 ") == 12.30
    assert _a_numero("-") is None
    assert _a_numero("\xa0") is None


def test_guardar_particiona_por_fecha(df, html, tmp_path):
    destino = guardar(df, html, base=tmp_path)
    assert destino.name == "fecha_corte=2026-12-04"
    assert (destino / "tasas.parquet").exists()
    assert (destino / "pagina.html").exists()