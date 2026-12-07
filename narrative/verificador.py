"""Verificador de cifras: el guardrail de salida de la narrativa.

Regla: todo número que aparezca en el texto debe existir en los hechos (con tolerancia de
redondeo). Si el LLM escribe una cifra que no está en los hechos, el texto no se publica.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

# Fechas (2026-12-04) primero, después números con signo: miles (1,349), decimal con coma
# a la peruana (18,4) y decimal con punto (14.7)
PATRON_FECHA = re.compile(r"\d{4}-\d{2}-\d{2}")
PATRON_NUMERO = re.compile(r"[+−-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?(?!\d)|[+−-]?\d+,\d{1,2}(?!\d)|[+−-]?\d+(?:\.\d+)?")

# Palabras que un banco no debería publicar sin respaldo
PROHIBIDAS = ["garantiza", "garantizado", "sin riesgo", "siempre funciona", "100% seguro"]


@dataclass
class Cifra:
    parrafo: str      # "titular", "parrafo_0", "recomendacion_1", ...
    inicio: int
    fin: int
    texto: str
    valor: float | str
    hecho: str | None  # nombre del hecho que la respalda, o None si no existe

    @property
    def ok(self) -> bool:
        return self.hecho is not None


def _valores_permitidos(hechos: dict) -> dict:
    """Valores numéricos de los hechos y su redondeo a 1 decimal. Nada de redondeos más gruesos:
    si se permitiera redondear a entero, un "+2" pasaría como respaldado por "+1.9"."""
    permitidos = {}
    for nombre, valor in hechos.items():
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            continue
        for v in {valor, round(valor, 1)}:
            permitidos.setdefault(float(v), nombre)
    return permitidos


def _buscar_hecho(valor: float, permitidos: dict, tolerancia: float) -> str | None:
    for v, nombre in permitidos.items():
        if abs(abs(valor) - abs(v)) <= tolerancia:
            return nombre
    return None


def extraer_cifras(secciones: dict[str, str], hechos: dict, tolerancia: float = 0.051) -> list[Cifra]:
    permitidos = _valores_permitidos(hechos)
    fechas = {v: k for k, v in hechos.items() if isinstance(v, str) and PATRON_FECHA.fullmatch(v)}
    cifras = []
    for seccion, texto in secciones.items():
        ocupado = []
        for m in PATRON_FECHA.finditer(texto):
            ocupado.append((m.start(), m.end()))
            cifras.append(Cifra(seccion, m.start(), m.end(), m.group(), m.group(), fechas.get(m.group())))
        for m in PATRON_NUMERO.finditer(texto):
            if any(a <= m.start() < b for a, b in ocupado):
                continue
            crudo = m.group().replace("−", "-")
            if re.fullmatch(r"[+-]?\d+,\d{1,2}", crudo):   # 18,4 -> 18.4
                crudo = crudo.replace(",", ".")
            valor = float(crudo.replace(",", ""))
            cifras.append(Cifra(seccion, m.start(), m.end(), m.group(), valor,
                                _buscar_hecho(valor, permitidos, tolerancia)))
    return sorted(cifras, key=lambda c: (c.parrafo, c.inicio))


def secciones_de(resumen: dict) -> dict[str, str]:
    secciones = {"titular": resumen["titular"]}
    secciones.update({f"parrafo_{i}": p for i, p in enumerate(resumen["parrafos"])})
    secciones.update({f"recomendacion_{i}": r for i, r in enumerate(resumen["recomendaciones"])})
    return secciones


def verificar(resumen: dict, hechos: dict) -> dict:
    """Devuelve el informe de verificación. `aprobado` es True solo si todo cuadra."""
    secciones = secciones_de(resumen)
    cifras = extraer_cifras(secciones, hechos)
    texto_completo = " ".join(secciones.values()).lower()
    prohibidas = [p for p in PROHIBIDAS if p in texto_completo]
    estructura_ok = (bool(resumen.get("titular")) and 2 <= len(resumen.get("parrafos", [])) <= 4
                     and 2 <= len(resumen.get("recomendaciones", [])) <= 4)
    malas = [c for c in cifras if not c.ok]
    return {
        "aprobado": not malas and not prohibidas and estructura_ok and len(cifras) > 0,
        "cifras_totales": len(cifras),
        "cifras_verificadas": len(cifras) - len(malas),
        "cifras_sin_respaldo": [c.texto for c in malas],
        "palabras_prohibidas": prohibidas,
        "estructura_ok": estructura_ok,
        "cifras": [{**asdict(c), "ok": c.ok} for c in cifras],
    }
