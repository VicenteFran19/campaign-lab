"""Exploración de la página de tasas de la SBS: abre el navegador, guarda captura y HTML.

Se usa una sola vez para entender la estructura antes de escribir el scraper.
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://www.sbs.gob.pe/app/pp/EstadisticasSAEEPortal/Paginas/TIActivaTipoCreditoEmpresa.aspx?tip=B"
SALIDA = Path("data/explorar")


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=False, slow_mo=300)  # visible y lento, para mirar
        pagina = navegador.new_page()
        pagina.goto(URL, wait_until="networkidle", timeout=60_000)

        pagina.screenshot(path=SALIDA / "sbs.png", full_page=True)
        (SALIDA / "sbs.html").write_text(pagina.content(), encoding="utf-8")

        tablas = pagina.locator("table")
        print("Título:", pagina.title())
        print("Tablas encontradas:", tablas.count())
        for i in range(tablas.count()):
            texto = tablas.nth(i).inner_text()
            if "Tarjetas" in texto:
                print(f"\n--- Tabla {i} contiene 'Tarjetas' ---")
                print(texto[:1500])

        input("\nRevisa el navegador y presiona Enter para cerrar...")
        navegador.close()


if __name__ == "__main__":
    main()