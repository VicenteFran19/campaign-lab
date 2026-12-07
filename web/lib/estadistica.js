// Las mismas fórmulas de analysis/experiments/power.py, en JavaScript para que corran en el navegador.

// Función de distribución acumulada de la normal estándar (aproximación de Abramowitz y Stegun 7.1.26)
export function normCdf(x) {
  const t = 1 / (1 + 0.3275911 * Math.abs(x) / Math.SQRT2);
  const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t
    * Math.exp(-(x * x) / 2);
  return x >= 0 ? (1 + y) / 2 : (1 - y) / 2;
}

// Inversa de la normal estándar (algoritmo de Acklam, error < 1.2e-9)
export function normPpf(p) {
  const a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239];
  const b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572];
  const c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783];
  const d = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416];
  const bajo = 0.02425;
  if (p < bajo) {
    const q = Math.sqrt(-2 * Math.log(p));
    return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
  }
  if (p > 1 - bajo) return -normPpf(1 - p);
  const q = p - 0.5;
  const r = q * q;
  return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q
    / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
}

export function tamanoMuestra(pBase, efecto, alpha = 0.05, poder = 0.8, ratio = 1) {
  const zA = normPpf(1 - alpha / 2);
  const zB = normPpf(poder);
  const pTrat = pBase + efecto;
  const varianza = pBase * (1 - pBase) + (pTrat * (1 - pTrat)) / ratio;
  const nControl = Math.ceil(((zA + zB) ** 2 * varianza) / efecto ** 2);
  const nTrat = Math.ceil(nControl * ratio);
  return { nControl, nTrat, nTotal: nControl + nTrat };
}

export function poder(pBase, efecto, nControl, nTrat, alpha = 0.05) {
  const zA = normPpf(1 - alpha / 2);
  const pTrat = pBase + efecto;
  const se = Math.sqrt((pBase * (1 - pBase)) / nControl + (pTrat * (1 - pTrat)) / nTrat);
  return normCdf(Math.abs(efecto) / se - zA);
}

export function efectoMinimoDetectable(pBase, nControl, nTrat, alpha = 0.05, poderObjetivo = 0.8) {
  const zA = normPpf(1 - alpha / 2);
  const zB = normPpf(poderObjetivo);
  return (zA + zB) * Math.sqrt(pBase * (1 - pBase) * (1 / nControl + 1 / nTrat));
}
