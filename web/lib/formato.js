// Formatos de números para mostrar en pantalla
export const pct = (x, dec = 1) => (x == null ? "—" : `${(x * 100).toFixed(dec)}%`);
export const pp = (x, dec = 1) => (x == null ? "—" : `${x >= 0 ? "+" : ""}${(x * 100).toFixed(dec)} pts`);
export const num = (x, dec = 2) => (x == null ? "—" : x.toLocaleString("es-PE", { maximumFractionDigits: dec }));
export const entero = (x) => (x == null ? "—" : Math.round(x).toLocaleString("es-PE"));
