"""Tests de la narrativa: el verificador atrapa cifras inventadas y el flujo nunca publica sin respaldo.

No llaman a ninguna API: el redactor se reemplaza por funciones falsas.
"""

import pytest

from narrative.generar import generar
from narrative.hechos import plantilla
from narrative.verificador import extraer_cifras, verificar

HECHOS = {
    "efecto_experimento_pts": 1.9, "activacion_control_pct": 18.4, "activacion_campana_pct": 20.3,
    "opt_out_veces": 2.0, "fecha_mercado": "2026-12-04", "mora_cambio_significativo": False,
}


def _texto(parrafo0: str) -> dict:
    return {"titular": "La campaña funciona (+1.9 pts).",
            "parrafos": [parrafo0, "Las bajas se multiplican por 2.0."],
            "recomendaciones": ["Enfocar la campaña.", "Revisar tasas al 2026-12-04."]}


def test_cifras_con_respaldo_aprueban():
    v = verificar(_texto("La activación pasa de 18.4% a 20.3%."), HECHOS)
    assert v["aprobado"]
    assert v["cifras_verificadas"] == v["cifras_totales"]


def test_cifra_inventada_se_detecta():
    v = verificar(_texto("La activación pasa de 18.4% a 25.0%."), HECHOS)
    assert not v["aprobado"]
    assert v["cifras_sin_respaldo"] == ["25.0"]


def test_no_se_permite_redondear_a_entero():
    # 20.3 existe; "20" sería un redondeo que cambia la cifra y no tiene respaldo
    v = verificar(_texto("La activación llega a 20%."), HECHOS)
    assert "20" in v["cifras_sin_respaldo"]


def test_fecha_inventada_se_detecta():
    v = verificar(_texto("Datos al 2026-11-30."), HECHOS)
    assert "2026-11-30" in v["cifras_sin_respaldo"]


def test_palabras_prohibidas():
    v = verificar(_texto("La campaña garantiza 18.4% de activación."), HECHOS)
    assert not v["aprobado"]
    assert "garantiza" in v["palabras_prohibidas"]


def test_posiciones_de_las_cifras():
    texto = "de 18.4% a 20.3%"
    cifras = extraer_cifras({"p": texto}, HECHOS)
    assert [texto[c.inicio:c.fin] for c in cifras] == ["18.4", "20.3"]


# --- Flujo completo con redactores falsos ------------------------------------

@pytest.fixture
def carpeta(tmp_path, monkeypatch):
    """Usa los hechos reales del proyecto, pero sin depender de la clave de API."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    return "web/public/data"


def test_sin_clave_usa_plantilla(carpeta):
    r = generar(carpeta)
    assert r["modo"] == "plantilla" and r["verificacion"]["aprobado"]


def test_llm_correcto_se_publica(carpeta):
    def redactor(hechos, errores):
        return plantilla(hechos), "modelo-falso"
    r = generar(carpeta, redactor=redactor)
    assert r["modo"] == "llm" and r["verificado"] and r["modelo"] == "modelo-falso"


def test_llm_que_inventa_reintenta_y_corrige(carpeta):
    llamadas = []

    def redactor(hechos, errores):
        llamadas.append(errores)
        texto = plantilla(hechos)
        if len(llamadas) == 1:
            texto["parrafos"][0] += " Además subió 99.9 puntos."
        return texto, "modelo-falso"

    r = generar(carpeta, redactor=redactor)
    assert r["modo"] == "llm"
    assert llamadas[1] == ["99.9"]  # el segundo intento recibió la cifra que falló


def test_llm_que_siempre_inventa_cae_a_plantilla(carpeta):
    def redactor(hechos, errores):
        texto = plantilla(hechos)
        texto["titular"] = "Subió 99.9 puntos"
        return texto, "modelo-falso"
    r = generar(carpeta, redactor=redactor)
    assert r["modo"] == "plantilla"
    assert "99.9" not in r["titular"]


def test_error_de_api_no_rompe_el_pipeline(carpeta):
    def redactor(hechos, errores):
        raise ConnectionError("sin internet")
    r = generar(carpeta, redactor=redactor)
    assert r["modo"] == "plantilla"
    assert "ConnectionError" in r["intentos"][0]["error"]


def test_decimal_con_coma_y_miles():
    hechos = {"a": 18.4, "b": 1349}
    cifras = extraer_cifras({"p": "pasa a 18,4% y suma 1,349 activaciones"}, hechos)
    assert [(c.texto, c.valor, c.ok) for c in cifras] == [("18,4", 18.4, True), ("1,349", 1349.0, True)]
