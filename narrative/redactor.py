"""Redactor: le pide a un LLM el resumen ejecutivo usando SOLO los hechos.

El modelo no calcula ni decide nada: recibe cifras ya calculadas y las pone en palabras.
La versión del prompt queda registrada en el resultado para poder auditar qué se le pidió.
"""

from __future__ import annotations

import json
import os

VERSION_PROMPT = "v1"

INSTRUCCIONES = """Eres analista senior de un banco peruano y escribes para el directorio.
Redacta en español neutro un resumen ejecutivo sobre una campaña de tarjeta de crédito.

Reglas obligatorias:
1. Usa SOLO las cifras del bloque HECHOS, escritas exactamente como aparecen (puedes redondear a 1 decimal).
2. No calcules cifras nuevas: ni sumas, ni restas, ni porcentajes derivados.
3. No inventes nombres de bancos, fechas ni datos que no estén en HECHOS.
4. Tono sobrio. No uses "garantiza", "sin riesgo" ni promesas absolutas.
5. Devuelve SOLO un JSON con esta forma:
   {"titular": str, "parrafos": [str, str, str], "recomendaciones": [str, str, str]}
"""


def construir_mensajes(hechos: dict, errores_previos: list[str] | None = None) -> list[dict]:
    contenido = "HECHOS:\n" + json.dumps(hechos, ensure_ascii=False, indent=1)
    if errores_previos:
        contenido += ("\n\nTu versión anterior usó cifras que NO están en HECHOS: "
                      + ", ".join(errores_previos) + ". Corrígelo usando solo cifras de HECHOS.")
    return [{"role": "system", "content": INSTRUCCIONES}, {"role": "user", "content": contenido}]


def redactar_con_openai(hechos: dict, errores_previos: list[str] | None = None) -> tuple[dict, str]:
    """Llama a la API de OpenAI. Requiere OPENAI_API_KEY y OPENAI_MODEL en el entorno (o en .env)."""
    from openai import OpenAI

    modelo = os.environ["OPENAI_MODEL"]
    cliente = OpenAI()  # lee OPENAI_API_KEY del entorno
    respuesta = cliente.chat.completions.create(
        model=modelo,
        messages=construir_mensajes(hechos, errores_previos),
        response_format={"type": "json_object"},
    )
    return json.loads(respuesta.choices[0].message.content), modelo
