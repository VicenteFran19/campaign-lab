import { GraficoEventStudy, GraficoRegiones } from "@/components/Graficos";
import PasoLab from "@/components/PasoLab";
import causal from "@/public/data/causal.json";
import regiones from "@/public/data/transacciones_region_mes.json";
import { num, pp } from "@/lib/formato";

export const metadata = { title: "Paso 3: Corrige · Campaign Lab" };

const trx = (x) => `${x >= 0 ? "+" : ""}${num(x)}`;

function FilaMetodo({ escenario, metodo, ingenuo, estimado, ic, verdad, f = pp }) {
  const contiene = ic[0] <= verdad && verdad <= ic[1];
  return (
    <tr>
      <td>{escenario}</td><td>{metodo}</td>
      <td className="num malo">{f(ingenuo)}</td><td className="num ok">{f(estimado)}</td>
      <td className="num">[{f(ic[0])}, {f(ic[1])}]</td>
      <td className="num"><strong>{f(verdad)}</strong> {contiene ? "✓" : ""}</td>
    </tr>
  );
}

export default function Corregir() {
  const { did, propensity, iv } = causal;
  return (
    <PasoLab paso="corregir" titulo="Corrige cuando no hubo experimento"
      porque="En la vida real muchas campañas se lanzan sin grupo de control. Aquí la misma campaña se lanzó de otras tres formas, y en cada una comparar directo engaña. Cada situación tiene su método."
      aprendiste={<>Con el método adecuado se recupera el efecto real aun sin experimento: los tres intervalos contienen la verdad. Ya sabemos que la campaña funciona. La pregunta ahora es <strong>a quién enviarla</strong>.</>}>
      <table>
        <thead><tr><th>Situación</th><th>Método</th><th className="num">Ingenuo</th><th className="num">Estimado</th><th className="num">IC 95%</th><th className="num">Real</th></tr></thead>
        <tbody>
          <FilaMetodo escenario="Piloto en Norte y Sur (trx/mes)" metodo="Difference-in-Differences" f={trx}
            ingenuo={did.dos_por_dos.comparacion_ingenua_post} estimado={did.regresion.did}
            ic={[did.regresion.ic_inf, did.regresion.ic_sup]} verdad={did.verdad} />
          <FilaMetodo escenario="Elegidos por ejecutivos" metodo="Propensity score (IPW)"
            ingenuo={propensity.diferencia_ingenua} estimado={propensity.ipw.att}
            ic={[propensity.ipw.ic_inf, propensity.ipw.ic_sup]} verdad={propensity.verdad} />
          <FilaMetodo escenario="Recordatorio por SMS" metodo="Variables instrumentales (2SLS)"
            ingenuo={iv.comparacion_ingenua_por_aceptacion} estimado={iv.tsls.late}
            ic={[iv.tsls.ic_inf, iv.tsls.ic_sup]} verdad={iv.verdad} />
        </tbody>
      </table>
      <p className="etiqueta">✓ = el intervalo de confianza contiene el efecto real.</p>

      <h2>Difference-in-Differences: el piloto regional</h2>
      <p>Norte y Sur transaccionan menos, pero se mueven igual que el resto hasta que llega la campaña. Se compara cuánto cambió cada grupo, no su nivel.</p>
      <div className="tarjeta"><GraficoRegiones datos={regiones} /></div>
      <h3 style={{ marginTop: "1.5rem" }}>Efecto mes a mes (event study)</h3>
      <p className="etiqueta">Antes del mes 9 el efecto es cero (tendencias paralelas); desde la campaña aparece y se mantiene.</p>
      <div className="tarjeta"><GraficoEventStudy datos={did.event_study} /></div>

      <h2>Propensity score: los elegidos por ejecutivos</h2>
      <p>Se reponderan los no elegidos para que se parezcan a los elegidos. Si funcionó, las diferencias caen por debajo de 0.1.</p>
      <table>
        <thead><tr><th>Variable</th><th className="num">Diferencia antes</th><th className="num">Después de IPW</th></tr></thead>
        <tbody>
          {Object.keys(propensity.balance_antes).map((k) => (
            <tr key={k}>
              <td>{k}</td>
              <td className={`num ${propensity.balance_antes[k] > 0.1 ? "malo" : ""}`}>{num(propensity.balance_antes[k], 3)}</td>
              <td className={`num ${propensity.balance_despues_ipw[k] > 0.1 ? "malo" : "ok"}`}>{num(propensity.balance_despues_ipw[k], 3)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2>Variables instrumentales: el SMS al azar</h2>
      <div className="grilla">
        <div className="tarjeta"><div className="etiqueta">Efecto de enviar el SMS (ITT)</div><div className="cifra">{pp(iv.wald.itt)}</div></div>
        <div className="tarjeta"><div className="etiqueta">Clientes que aceptaron solo por el SMS</div><div className="cifra">{num(iv.wald.primera_etapa * 100, 1)}%</div></div>
        <div className="tarjeta"><div className="etiqueta">Efecto en ellos (LATE)</div><div className="cifra ok">{pp(iv.tsls.late)}</div><div className="etiqueta">F de la primera etapa: {num(iv.tsls.f_primera_etapa, 0)} (debe superar 10)</div></div>
      </div>
    </PasoLab>
  );
}
