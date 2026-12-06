"""Diseño de experimentos A/B para métricas de conversión (proporciones).

Responde las tres preguntas antes de lanzar una campaña:
  1. ¿Cuántos clientes necesito?         -> tamano_muestra
  2. ¿Qué efecto mínimo puedo detectar?  -> efecto_minimo_detectable (MDE)
  3. ¿Qué probabilidad tengo de verlo?   -> poder

Usa la aproximación normal para la diferencia de dos proporciones.
`ratio` = tratados / control (ej. 9 si el control es el 10%).
"""

from __future__ import annotations

import math

from scipy.stats import norm


def _z(alpha: float, poder: float) -> tuple[float, float]:
    return norm.ppf(1 - alpha / 2), norm.ppf(poder)


def tamano_muestra(p_base: float, efecto: float, alpha: float = 0.05,
                   poder: float = 0.80, ratio: float = 1.0) -> dict:
    """Clientes necesarios en control y tratamiento para detectar `efecto`."""
    z_a, z_b = _z(alpha, poder)
    p_trat = p_base + efecto
    varianza = p_base * (1 - p_base) + p_trat * (1 - p_trat) / ratio
    n_control = math.ceil((z_a + z_b) ** 2 * varianza / efecto ** 2)
    n_trat = math.ceil(n_control * ratio)
    return {"n_control": n_control, "n_tratamiento": n_trat, "n_total": n_control + n_trat}


def poder(p_base: float, efecto: float, n_control: int, n_trat: int, alpha: float = 0.05) -> float:
    """Probabilidad de detectar `efecto` con los tamaños dados."""
    z_a = norm.ppf(1 - alpha / 2)
    p_trat = p_base + efecto
    se = math.sqrt(p_base * (1 - p_base) / n_control + p_trat * (1 - p_trat) / n_trat)
    return float(norm.cdf(abs(efecto) / se - z_a))


def efecto_minimo_detectable(p_base: float, n_control: int, n_trat: int,
                             alpha: float = 0.05, poder_objetivo: float = 0.80) -> float:
    """Menor efecto que el experimento detecta con el poder objetivo."""
    z_a, z_b = _z(alpha, poder_objetivo)
    return (z_a + z_b) * math.sqrt(p_base * (1 - p_base) * (1 / n_control + 1 / n_trat))