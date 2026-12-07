"""Ingesta de tasas de interés activas promedio por banco y tipo de crédito (SBS).

Dos piezas separadas a propósito:
  - descargar_html(): usa Playwright para abrir la página (ASP.NET + Telerik), elegir la fecha
    y devolver el HTML. Es la única parte que necesita navegador e internet.
  - parsear(): convierte ese HTML en una tabla larga. Es una función pura: se testea sin navegador.

Uso:
    python -m ingestion.sbs                     # último día disponible
    python -m ingestion.sbs --fecha 2026-11-30  # una fecha específica
"""

from __future__ import annotations

import argparse
import re
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

URL = "https://www.sbs.gob.pe/app/pp/EstadisticasSAEEPortal/Paginas/TIActivaTipoCreditoEmpresa.aspx?tip=B"
PREFIJO = "ctl00_cphContent_"
GRILLAS = {"MN": "rpgActualMn", "ME": "rpgActualMex"}  # moneda nacional / extranjera
AGENTE = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36")
DEPURACION = Path("data/debug/sbs")


# ---------------------------------------------------------------------------
# Descarga (Playwright)
# ---------------------------------------------------------------------------

def descargar_html(fecha: date | None = None, headless: bool = True) -> str:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=headless)
        # En modo headless Chrome se anuncia como "HeadlessChrome" y algunos portales lo bloquean.
        # Se presenta como un navegador normal de Lima.
        contexto = navegador.new_context(user_agent=AGENTE, locale="es-PE", timezone_id="America/Lima",
                                         viewport={"width": 1366, "height": 900})
        pagina = contexto.new_page()
        try:
            pagina.goto(URL, wait_until="networkidle", timeout=60_000)
            if fecha is not None:
                _elegir_fecha(pagina, fecha)
            pagina.locator(f"#{PREFIJO}{GRILLAS['MN']}_ctl00_DataZone_DT").wait_for(timeout=30_000)
            html = pagina.content()
        except Exception:
            _guardar_evidencia(pagina)  # captura de lo que vio el navegador, para diagnosticar
            raise
        finally:
            navegador.close()
    return html


def _guardar_evidencia(pagina, carpeta: Path = DEPURACION) -> None:
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        pagina.screenshot(path=str(carpeta / "pantalla.png"), full_page=True)
        (carpeta / "pagina.html").write_text(pagina.content(), encoding="utf-8")
        print(f"Evidencia guardada en {carpeta} | título: {pagina.title()!r} | url: {pagina.url}")
    except Exception as e:  # la evidencia nunca debe tapar el error original
        print(f"No se pudo guardar la evidencia: {e}")

def _elegir_fecha(pagina, fecha: date) -> None:
    """Cambia la fecha con la API del control de Telerik y espera a que la página se actualice.

    Escribir en el campo no basta: el control guarda la fecha en un estado interno (ClientState)
    que es lo que viaja al servidor. Por eso se usa su API de JavaScript: $find(id).set_selectedDate.
    """
    from playwright.sync_api import expect

    etiqueta = pagina.locator(f"#{PREFIJO}lblMensajeFecha")
    texto_antes = etiqueta.inner_text()
    pagina.evaluate(
        "([id, a, m, d]) => $find(id).set_selectedDate(new Date(a, m - 1, d))",
        [f"{PREFIJO}rdpDate", fecha.year, fecha.month, fecha.day],
    )
    pagina.locator(f"#{PREFIJO}btnConsultar").click()
    # el botón hace un postback: se espera a que cambie el subtítulo con la fecha de corte.
    # expect() reintenta solo hasta que se cumple, aunque la página se recargue en el camino.
    expect(etiqueta).not_to_have_text(texto_antes, timeout=30_000)
    pagina.wait_for_load_state("networkidle")


# ---------------------------------------------------------------------------
# Parseo (sin navegador)
# ---------------------------------------------------------------------------

def _limpiar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto.replace("\xa0", " ")).strip()


def _a_numero(texto: str) -> float | None:
    t = _limpiar(texto)
    return None if t in {"", "-"} else float(t.replace(",", ""))


def fecha_corte(html: str) -> date:
    soup = BeautifulSoup(html, "html.parser")
    titulo = soup.find(id=f"{PREFIJO}lblMensajeFecha")
    texto = titulo.get_text(" ") if titulo else soup.get_text(" ")
    m = re.search(r"(\d{2}/\d{2}/\d{4})", texto)
    if not m:
        raise ValueError("No se encontró la fecha de corte en el HTML")
    return datetime.strptime(m.group(1), "%d/%m/%Y").date()


def parsear(html: str) -> pd.DataFrame:
    """Devuelve una fila por (moneda, categoría, producto, banco) con la tasa anual en %."""
    soup = BeautifulSoup(html, "html.parser")
    corte = fecha_corte(html)
    filas = []
    for moneda, grilla in GRILLAS.items():
        raiz = soup.find(id=f"{PREFIJO}{grilla}")
        datos = soup.find(id=f"{PREFIJO}{grilla}_ctl00_DataZone_DT")
        if raiz is None or datos is None:
            continue
        bancos = [_limpiar(th.get_text()) for th in datos.select("th.rpgColumnHeader")]
        celdas = [td.get_text() for td in datos.select("td.rpgDataCell")]
        encabezados = [td for td in raiz.select("td.rpgRowHeader") if not td.find_parent(id=datos["id"])]
        if len(celdas) != len(encabezados) * len(bancos):
            raise ValueError(f"{moneda}: {len(celdas)} celdas no cuadran con "
                             f"{len(encabezados)} filas x {len(bancos)} bancos")
        categoria = None
        for i, td in enumerate(encabezados):
            nombre = _limpiar(td.get_text())
            es_categoria = td.find("b") is not None
            if es_categoria:
                categoria = nombre
            for j, banco in enumerate(bancos):
                filas.append({
                    "fecha_corte": corte,
                    "moneda": moneda,
                    "categoria": categoria,
                    "producto": nombre if not es_categoria else "Total categoría",
                    "banco": banco,
                    "tasa_anual_pct": _a_numero(celdas[i * len(bancos) + j]),
                })
    if not filas:
        raise ValueError("No se encontraron grillas de tasas en el HTML")
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# Guardado en la capa raw
# ---------------------------------------------------------------------------

def guardar(df: pd.DataFrame, html: str, base: str | Path = "data/raw/sbs") -> Path:
    corte = df.fecha_corte.iloc[0]
    destino = Path(base) / f"fecha_corte={corte.isoformat()}"
    destino.mkdir(parents=True, exist_ok=True)
    df = df.assign(extraido_en=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    df.to_parquet(destino / "tasas.parquet", index=False)
    (destino / "pagina.html").write_text(html, encoding="utf-8")  # evidencia de la fuente
    return destino


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingesta de tasas activas por banco (SBS)")
    parser.add_argument("--fecha", type=date.fromisoformat, default=None, help="AAAA-MM-DD")
    parser.add_argument("--ver", action="store_true", help="mostrar el navegador")
    args = parser.parse_args()

    html = descargar_html(args.fecha, headless=not args.ver)
    df = parsear(html)
    if args.fecha and df.fecha_corte.iloc[0] != args.fecha:
        print(f"Aviso: se pidió {args.fecha} y la SBS devolvió {df.fecha_corte.iloc[0]} "
              "(¿día no hábil o sin publicación?)")
    destino = guardar(df, html)
    tarjetas = df.query("moneda == 'MN' and categoria == 'Consumo' and producto == 'Tarjetas de Crédito'").dropna(subset=["tasa_anual_pct"])
    print(f"{len(df)} filas guardadas en {destino}")
    print(tarjetas[["banco", "tasa_anual_pct"]].to_string(index=False))


if __name__ == "__main__":
    main()
