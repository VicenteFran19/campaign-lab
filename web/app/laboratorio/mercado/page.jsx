import { GraficoMercado } from "@/components/Graficos";
import mercado from "@/public/data/mercado_tarjetas.json";
import { num } from "@/lib/formato";

export const metadata = { title: "Mercado de tarjetas · Campaign Lab" };

export default function Mercado() {
  const fechas = [...new Set(mercado.map((d) => d.fecha_corte))].sort();
  const ultima = fechas[fechas.length - 1];
  const hoy = mercado.filter((d) => d.fecha_corte === ultima);
  const promedio = hoy[0]?.promedio_sistema;
  const anterior = fechas.length > 1 ? fechas[fechas.length - 2] : null;
  const previo = Object.fromEntries(mercado.filter((d) => d.fecha_corte === anterior).map((d) => [d.banco, d.tasa_anual_pct]));

  return (
    <>
      <h1>Mercado de tarjetas de crédito</h1>
      <p className="bajada">
        Tasa de interés anual promedio de tarjetas de consumo en soles, por banco. Datos reales
        de la SBS, extraídos automáticamente con Playwright.
      </p>
      <div className="grilla">
        <div className="tarjeta">
          <div className="etiqueta">Promedio del sistema al {ultima}</div>
          <div className="cifra">{num(promedio)}%</div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">Más barata</div>
          <div className="cifra ok">{num(hoy[0]?.tasa_anual_pct)}%</div>
          <div className="etiqueta">{hoy[0]?.banco}</div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">Más cara</div>
          <div className="cifra alerta">{num(hoy[hoy.length - 1]?.tasa_anual_pct)}%</div>
          <div className="etiqueta">{hoy[hoy.length - 1]?.banco}</div>
        </div>
      </div>

      <h2>Tasa por banco</h2>
      <div className="tarjeta"><GraficoMercado datos={hoy} promedio={promedio} /></div>

      <h2>Detalle</h2>
      <table>
        <thead>
          <tr><th>#</th><th>Banco</th><th className="num">Tasa anual</th><th className="num">vs. promedio</th>{anterior && <th className="num">Cambio desde {anterior}</th>}</tr>
        </thead>
        <tbody>
          {hoy.map((d) => {
            const cambio = previo[d.banco] != null ? d.tasa_anual_pct - previo[d.banco] : null;
            return (
              <tr key={d.banco}>
                <td>{d.ranking_mas_barata}</td>
                <td>{d.banco}</td>
                <td className="num">{num(d.tasa_anual_pct)}%</td>
                <td className={`num ${d.diferencia_vs_promedio <= 0 ? "ok" : "alerta"}`}>{d.diferencia_vs_promedio > 0 ? "+" : ""}{num(d.diferencia_vs_promedio)}</td>
                {anterior && <td className="num">{cambio == null ? "—" : `${cambio > 0 ? "+" : ""}${num(cambio)}`}</td>}
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="etiqueta">Fuente: SBS, tasas activas anuales de operaciones en moneda nacional de los últimos 30 días útiles. {fechas.length} fecha(s) descargada(s).</p>
    </>
  );
}
