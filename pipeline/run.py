"""Pipeline por capas en DuckDB: raw (parquet) -> clean (tipado y validado) -> gold (listo para la web).

Cada archivo .sql de una capa crea una tabla con su mismo nombre (clean/clientes.sql -> clean.clientes).
Después de cada capa se corren las reglas de calidad; si alguna falla, el pipeline se detiene.

Uso:
    python -m pipeline.run
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import duckdb

from pipeline.checks import CHECKS

SQL_DIR = Path(__file__).parent / "sql"
CAPAS = ["clean", "gold"]


class CalidadError(RuntimeError):
    pass


def construir_capa(con: duckdb.DuckDBPyConnection, capa: str, raw: str) -> list[str]:
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {capa}")
    tablas = []
    for archivo in sorted((SQL_DIR / capa).glob("*.sql")):
        consulta = archivo.read_text(encoding="utf-8").replace("{raw}", raw)
        tabla = f"{capa}.{archivo.stem}"
        con.execute(f"CREATE OR REPLACE TABLE {tabla} AS {consulta}")
        tablas.append(tabla)
    return tablas


def validar_capa(con: duckdb.DuckDBPyConnection, capa: str) -> list[tuple[str, int]]:
    resultados = [(nombre, con.execute(sql).fetchone()[0]) for nombre, sql in CHECKS.get(capa, {}).items()]
    fallas = [(n, c) for n, c in resultados if c]
    for nombre, conteo in resultados:
        print(f"  {'OK   ' if not conteo else 'FALLA'} {nombre}" + (f" ({conteo} filas)" if conteo else ""))
    if fallas:
        raise CalidadError(f"Capa {capa}: {len(fallas)} regla(s) de calidad fallaron")
    return resultados


def ejecutar(raw: str | Path = "data/raw", db: str | Path = "data/warehouse/campaign_lab.duckdb") -> None:
    raw = Path(raw).as_posix()
    Path(db).parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(db)) as con:
        for capa in CAPAS:
            inicio = time.perf_counter()
            tablas = construir_capa(con, capa, raw)
            print(f"[{capa}] {len(tablas)} tablas en {time.perf_counter() - inicio:.1f}s")
            for t in tablas:
                print(f"  {t}: {con.execute(f'SELECT count(*) FROM {t}').fetchone()[0]:,} filas")
            print(f"[{capa}] calidad:")
            validar_capa(con, capa)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw", default="data/raw")
    parser.add_argument("--db", default="data/warehouse/campaign_lab.duckdb")
    args = parser.parse_args()
    ejecutar(args.raw, args.db)


if __name__ == "__main__":
    main()