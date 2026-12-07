import BarrasMercado from "@/components/BarrasMercado";
import PasoLab from "@/components/PasoLab";
import ResumenIA from "@/components/ResumenIA";
import mercado from "@/public/data/mercado_tarjetas.json";
import resumen from "@/public/data/resumen.json";
import { num } from "@/lib/formato";

export const metadata = { title: "Paso 5: Decide · Campaign Lab" };

export default function Decidir() {
  const fechas = [...new Set(mercado.map((d) => d.fecha_corte))].sort();
  const ultima = fechas.at(-1);
  const anterior = fechas.length > 1 ? fechas.at(-2) : null;
  const hoy = mercado.filter((d) => d.fecha_corte === ultima);
  const previo = Object.fromEntries(mercado.filter((d) => d.fecha_corte === anterior).map((d) => [d.banco, d.tasa_anual_pct]));
  const promedio = hoy[0]?.promedio_sistema;
  return (
    <PasoLab paso="decidir" titulo="Decide"
      porque="Ya sabes que la campaña funciona, cuánto cuesta y a quién enviarla. Falta mirar el mercado, porque la oferta compite con las tasas de los demás bancos, y escribir la recomendación."
      aprendiste={<>Recorriste el camino completo de un equipo de datos: diseñar, medir, corregir, elegir y decidir. Y la recomendación final la escribió una IA que no pudo inventar ni una cifra.</>}>
      <h2>El mercado: tasas reales de tarjetas (SBS, {ultima})</h2>
      <BarrasMercado datos={hoy} promedio={promedio} />
      {anterior && (
        <table style={{ marginTop: "1rem" }}>
          <thead><tr><th>#</th><th>Banco</th><th className="num">Tasa</th><th className="num">vs. promedio</th><th className="num">Cambio desde {anterior}</th></tr></thead>
          <tbody>
            {hoy.map((d) => {
              const cambio = previo[d.banco] != null ? d.tasa_anual_pct - previo[d.banco] : null;
              return (
                <tr key={d.banco}>
                  <td>{d.ranking_mas_barata}</td><td>{d.banco}</td>
                  <td className="num">{num(d.tasa_anual_pct)}%</td>
                  <td className={`num ${d.diferencia_vs_promedio <= 0 ? "ok" : "alerta"}`}>{d.diferencia_vs_promedio > 0 ? "+" : ""}{num(d.diferencia_vs_promedio)}</td>
                  <td className="num">{cambio == null ? "—" : `${cambio > 0 ? "+" : ""}${num(cambio)}`}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}

      <h2>La recomendación</h2>
      <p>
        Un modelo de lenguaje redacta el resumen usando solo una lista cerrada de cifras. Un verificador
        extrae cada número del texto y lo busca entre esas cifras: si alguno no aparece, el texto se
        rechaza, se le pide al modelo corregirlo y, si sigue fallando, se publica una plantilla.
      </p>
      <ResumenIA resumen={resumen} detalle />
    </PasoLab>
  );
}
