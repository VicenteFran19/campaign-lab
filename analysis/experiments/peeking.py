"""Simulación: por qué mirar el A/B antes de tiempo da falsos positivos.

Se corren muchos experimentos A/A (la campaña NO tiene efecto). Comparamos:
  - Mirar una sola vez, al final         -> ~5% de falsos positivos (lo prometido por alpha)
  - Mirar todos los días y parar al ver p<0.05 -> muchos más falsos positivos
"""

from __future__ import annotations

import numpy as np
from scipy.stats import norm


def simular(n_experimentos: int = 2000, dias: int = 30, clientes_por_dia: int = 500,
            p_base: float = 0.18, alpha: float = 0.05, seed: int = 7) -> dict:
    rng = np.random.default_rng(seed)
    z_crit = norm.ppf(1 - alpha / 2)
    n = clientes_por_dia // 2  # por grupo y por día

    # conversiones diarias acumuladas en cada grupo (sin efecto real)
    conv_c = rng.binomial(n, p_base, size=(n_experimentos, dias)).cumsum(axis=1)
    conv_t = rng.binomial(n, p_base, size=(n_experimentos, dias)).cumsum(axis=1)
    n_acum = n * np.arange(1, dias + 1)

    p_c, p_t = conv_c / n_acum, conv_t / n_acum
    p_pool = (conv_c + conv_t) / (2 * n_acum)
    se = np.sqrt(p_pool * (1 - p_pool) * (2 / n_acum))
    significativo = np.abs(p_t - p_c) / se > z_crit  # matriz experimentos x días

    return {
        "falsos_positivos_mirando_al_final": float(significativo[:, -1].mean()),
        "falsos_positivos_mirando_cada_dia": float(significativo.any(axis=1).mean()),
        "alpha_prometido": alpha,
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simular(), indent=2, ensure_ascii=False))