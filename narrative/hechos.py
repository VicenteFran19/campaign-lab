"""Hechos: las únicas cifras que la narrativa puede usar.

Se extraen de los JSON ya calculados por el pipeline. Ni la plantilla ni (más adelante) el LLM
calculan nada: solo redactan a partir de estos hechos.
"""

from __future__ import annotations

import json
from pathlib import Path

DATOS_WEB = Path("web/public/data")


def _leer(nombre: str, carpeta: Path) -> dict | list:
    return json.loads((carpeta / f"{nombre}.json").read_text(encoding="utf-8"))


def extraer_hechos(carpeta: str | Path = DATOS_WEB) -> dict:
    carpeta = Path(carpeta)
    exp = _leer("experimento", carpeta)
    causal = _leer("causal", carpeta)
    uplift = _leer("uplift", carpeta)
    mercado = _leer("mercado_tarjetas", carpeta)

    ultima = max(d["fecha_corte"] for d in mercado)
    hoy = sorted((d for d in mercado if d["fecha_corte"] == ultima), key=lambda d: d["tasa_anual_pct"])
    v = uplift["validacion"]
    return {
        "efecto_experimento_pts": round(exp["activacion"]["diferencia"] * 100, 1),
        "activacion_control_pct": round(exp["activacion"]["control"] * 100, 1),
        "activacion_campana_pct": round(exp["activacion"]["tratamiento"] * 100, 1),
        "opt_out_control_pct": round(exp["guardrails"]["opt_out"]["control"] * 100, 1),
        "opt_out_campana_pct": round(exp["guardrails"]["opt_out"]["tratamiento"] * 100, 1),
        "mora_cambio_significativo": exp["guardrails"]["mora_30_90d"]["p_valor"] < 0.05,
        "ingenuo_ejecutivos_pts": round(causal["propensity"]["diferencia_ingenua"] * 100, 1),
        "corregido_ejecutivos_pts": round(causal["propensity"]["ipw"]["att"] * 100, 1),
        "uplift_pct_del_maximo": round(v["s_learner"]["pct_del_oraculo"] * 100),
        "clasico_pct_del_maximo": round(v["respuesta"]["pct_del_oraculo"] * 100),
        "clasico_pct_seguros": round(v["respuesta"]["mezcla_top"].get("seguro", 0) * 100),
        "fecha_mercado": ultima,
        "tasa_promedio_mercado_pct": hoy[0]["promedio_sistema"],
        "banco_mas_barato": hoy[0]["banco"],
        "tasa_mas_barata_pct": hoy[0]["tasa_anual_pct"],
    }


def plantilla(h: dict) -> dict:
    """Texto determinístico armado solo con los hechos. Es el respaldo si el LLM falla."""
    veces = h["opt_out_campana_pct"] / h["opt_out_control_pct"]
    return {
        "titular": f"La campaña funciona (+{h['efecto_experimento_pts']} pts), pero hay que elegir mejor a quién enviarla.",
        "parrafos": [
            f"El experimento muestra que la campaña sube la activación de {h['activacion_control_pct']}% a "
            f"{h['activacion_campana_pct']}%, es decir, +{h['efecto_experimento_pts']} puntos. La comparación "
            f"ingenua del reporte, que decía +{h['ingenuo_ejecutivos_pts']} puntos, estaba inflada por la forma "
            f"en que los ejecutivos eligieron a los clientes; corregida, da +{h['corregido_ejecutivos_pts']} puntos.",
            f"El costo: las bajas de comunicaciones pasan de {h['opt_out_control_pct']}% a "
            f"{h['opt_out_campana_pct']}% ({veces:.1f} veces). "
            + ("La mora no cambia de forma significativa." if not h["mora_cambio_significativo"]
               else "La mora también aumenta de forma significativa."),
            f"El modelo clásico, que elige a quien más activa, captura el {h['clasico_pct_del_maximo']}% del "
            f"máximo posible y gasta el {h['clasico_pct_seguros']}% de la campaña en clientes que activaban igual. "
            f"El modelo de uplift captura el {h['uplift_pct_del_maximo']}%.",
        ],
        "recomendaciones": [
            "Escalar la campaña solo a los clientes que el modelo de uplift prioriza.",
            "Excluir a los clientes con alto riesgo de darse de baja antes de enviar.",
            f"Revisar la oferta frente al mercado: el promedio de tarjetas es {h['tasa_promedio_mercado_pct']}% "
            f"y la más barata es {h['banco_mas_barato']} con {h['tasa_mas_barata_pct']}% (SBS, {h['fecha_mercado']}).",
        ],
    }


def resumen_plantilla(carpeta: str | Path = DATOS_WEB) -> dict:
    hechos = extraer_hechos(carpeta)
    return {"modo": "plantilla", "verificado": None, "hechos": hechos, **plantilla(hechos)}