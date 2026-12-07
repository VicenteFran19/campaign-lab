"use client";

import { useVisible } from "@/lib/useVisible";
import { num } from "@/lib/formato";

// Tasas por banco: las barras crecen una tras otra al aparecer en pantalla.
export default function BarrasMercado({ datos, promedio }) {
  const [ref, visible] = useVisible(0.3);
  const max = Math.max(...datos.map((d) => d.tasa_anual_pct)) * 1.05;
  return (
    <div ref={ref} className="mercado">
      {datos.map((d, i) => (
        <div key={d.banco} className="mercado-fila">
          <span className="mercado-banco">{d.banco}</span>
          <div className="mercado-pista">
            <div className={`mercado-barra ${d.tasa_anual_pct <= promedio ? "ok" : "alerta"}`}
              style={{ width: visible ? `${(d.tasa_anual_pct / max) * 100}%` : 0, transitionDelay: `${i * 70}ms` }} />
            <div className="mercado-promedio" style={{ left: `${(promedio / max) * 100}%` }} />
          </div>
          <span className="mercado-valor">{num(d.tasa_anual_pct, 1)}%</span>
        </div>
      ))}
      <p className="etiqueta">La línea punteada es el promedio del sistema: {num(promedio)}%.</p>
    </div>
  );
}
