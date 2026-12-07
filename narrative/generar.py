"""Genera el resumen de la decisión: LLM + verificador, con plantilla de respaldo.

Flujo:
  1. Extraer hechos de los JSON ya calculados.
  2. Pedir el texto al LLM.
  3. Verificar cada cifra. Si alguna no tiene respaldo, reintentar diciéndole cuáles fallaron.
  4. Si tras los reintentos sigue fallando (o no hay clave de API), publicar la plantilla.
La web nunca muestra una cifra sin respaldo, y el pipeline nunca se rompe por el LLM.

Uso:
    python -m narrative.generar
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from narrative.hechos import DATOS_WEB, extraer_hechos, plantilla
from narrative.redactor import VERSION_PROMPT, redactar_con_openai
from narrative.verificador import verificar

Redactor = Callable[[dict, list[str] | None], tuple[dict, str]]


def generar(carpeta: str | Path = DATOS_WEB, redactor: Redactor | None = None,
            intentos: int = 3) -> dict:
    hechos = extraer_hechos(carpeta)
    base = {"hechos": hechos, "version_prompt": VERSION_PROMPT,
            "generado_en": datetime.now(timezone.utc).isoformat(timespec="seconds")}

    if redactor is None:
        if not (os.environ.get("OPENAI_API_KEY") and os.environ.get("OPENAI_MODEL")):
            texto = plantilla(hechos)
            return {**base, "modo": "plantilla", "motivo": "sin clave de API",
                    "verificado": True, "verificacion": verificar(texto, hechos), **texto}
        redactor = redactar_con_openai

    errores: list[str] | None = None
    historial = []
    for intento in range(1, intentos + 1):
        try:
            texto, modelo = redactor(hechos, errores)
            informe = verificar(texto, hechos)
        except Exception as e:  # respuesta mal formada, error de red, etc.
            historial.append({"intento": intento, "error": f"{type(e).__name__}: {e}"})
            continue
        historial.append({"intento": intento, "aprobado": informe["aprobado"],
                          "cifras_sin_respaldo": informe["cifras_sin_respaldo"]})
        if informe["aprobado"]:
            return {**base, "modo": "llm", "modelo": modelo, "verificado": True,
                    "verificacion": informe, "intentos": historial, **texto}
        errores = informe["cifras_sin_respaldo"] + informe["palabras_prohibidas"]

    texto = plantilla(hechos)
    solo_errores = all("error" in i for i in historial)
    motivo = "no se pudo llamar al LLM" if solo_errores else "el texto del LLM no pasó la verificación"
    return {**base, "modo": "plantilla", "motivo": motivo,
            "verificado": True, "verificacion": verificar(texto, hechos), "intentos": historial, **texto}


def main() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv()  # lee OPENAI_API_KEY y OPENAI_MODEL del archivo .env si existe
    except ImportError:
        pass
    resumen = generar()
    destino = Path(DATOS_WEB) / "resumen.json"
    destino.write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    v = resumen["verificacion"]
    print(f"Modo: {resumen['modo']}" + (f" ({resumen['motivo']})" if "motivo" in resumen else ""))
    print(f"Cifras verificadas: {v['cifras_verificadas']} de {v['cifras_totales']}")
    for i in resumen.get("intentos", []):
        print("  intento", i)
    print("\n" + resumen["titular"])


if __name__ == "__main__":
    main()
