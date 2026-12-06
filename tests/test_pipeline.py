"""Tests del pipeline: se construye de punta a punta en una carpeta temporal y se rompen datos a propósito."""

import shutil
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from ingestion.sbs import guardar, parsear
from pipeline.run import CalidadError, ejecutar
from synthetic.generate import generar

FIXTURE = Path(__file__).parent / "fixtures" / "sbs_tasas_bancos.html"


@pytest.fixture(scope="module")
def raw(tmp_path_factory):
    base = tmp_path_factory.mktemp("raw")
    generar("config.yaml", base / "synthetic")
    html = FIXTURE.read_text(encoding="utf-8")
    guardar(parsear(html), html, base=base / "sbs")
    return base


def test_pipeline_completo(raw, tmp_path):
    db = tmp_path / "lab.duckdb"
    ejecutar(raw, db)
    with duckdb.connect(str(db), read_only=True) as con:
        tablas = {r[0] for r in con.execute(
            "SELECT schema_name || '.' || table_name FROM duckdb_tables()").fetchall()}
        assert {"clean.clientes", "clean.tasas_sbs", "gold.resumen_escenarios", "gold.mercado_tarjetas"} <= tablas
        bbva = con.execute("SELECT tasa_anual_pct FROM gold.mercado_tarjetas WHERE banco = 'BBVA'").fetchone()[0]
        assert bbva == 78.73


def test_tasas_duplicadas_se_quedan_con_la_extraccion_mas_reciente(raw, tmp_path):
    # la misma fecha de corte aparece en dos carpetas: una extracción vieja y otra nueva con un valor distinto
    copia = tmp_path / "raw"
    shutil.copytree(raw, copia)
    vieja = pd.read_parquet(copia / "sbs" / "fecha_corte=2026-12-04" / "tasas.parquet")
    nueva = vieja.copy()
    nueva["extraido_en"] = "2099-01-01T00:00:00+00:00"
    nueva.loc[nueva.banco == "BBVA", "tasa_anual_pct"] = 99.99
    (copia / "sbs" / "reproceso").mkdir()
    nueva.to_parquet(copia / "sbs" / "reproceso" / "tasas.parquet", index=False)

    db = tmp_path / "lab.duckdb"
    ejecutar(copia, db)
    with duckdb.connect(str(db), read_only=True) as con:
        bbva = con.execute("SELECT tasa_anual_pct FROM gold.mercado_tarjetas WHERE banco = 'BBVA'").fetchone()[0]
    assert bbva == 99.99


def test_regla_de_calidad_detiene_el_pipeline(raw, tmp_path):
    malo = tmp_path / "raw_malo"
    shutil.copytree(raw, malo)
    clientes = malo / "synthetic" / "clientes.parquet"
    df = pd.read_parquet(clientes)
    pd.concat([df, df.head(1)]).to_parquet(clientes, index=False)  # cliente duplicado
    with pytest.raises(CalidadError):
        ejecutar(malo, tmp_path / "lab.duckdb")