import { GraficoEventStudy, GraficoRegiones } from "@/components/Graficos";
import causal from "@/public/data/causal.json";
import experimento from "@/public/data/experimento.json";
import regiones from "@/public/data/transacciones_region_mes.json";
import { num, pct, pp } from "@/lib/formato";

export const metadata = { title: "Medir el impacto · Campaign Lab" };

function FilaMetodo({ escenario, metodo, ingenuo, estimado, ic, verdad, f = pp }) {
  const contiene = ic && ic[0] <= verdad && verdad <= ic[1];
  return (
    <tr>
      <td>{escenario}</td>
      <td>{metodo}</td>
      <td className="num malo">{f(ingenuo)}</td>
      <td className="num ok">{f(estimado)}</td>
      <td className="num">{ic ? `[${f(ic[0])}, ${f(ic[1])}]` : "—"}</td>
      <td className="num"><strong>{f(verdad)}</strong> {contiene ? "✓" : ""}</td>
    </tr>
  );
}

export default function Medir() {
  const a = experimento.activacion;
  const g = experimento.guardrails;
  const { did, propensity, iv } = causal;
  const trx = (x) => `${x >= 0 ? "+" : ""}${num(x)}`;
  return (
    <>
      <h1>Medir el impacto</h1>
      <p className="bajada">¿La campaña funcionó? Primero con el experimento; después, cuando no lo hubo.</p>

      <h2>El experimento (escenario A)</h2>
      <div className="grilla">
        <div className="tarjeta">
          <div className="etiqueta">1. Reparto de grupos (SRM)</div>
          <div className={`cifra ${experimento.srm.ok ? "ok" : "malo"}`}>{experimento.srm.ok ? "Correcto" : "Roto"}</div>
          <div className="etiqueta">{pct(experimento.srm.prop_control_observada, 2)} en control (diseñado: 10%)</div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">2. Activación a 90 días</div>
          <div className="cifra ok">{pp(a.diferencia)}</div>
          <div className="etiqueta">{pct(a.control)} → {pct(a.tratamiento)} · IC 95% [{pp(a.ic_inf)}, {pp(a.ic_sup)}] · p {a.p_valor < 0.001 ? "< 0.001" : num(a.p_valor, 3)}</div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">3. CUPED en facturación</div>
          <div className="cifra">−{pct(experimento.facturacion_cuped.reduccion_varianza, 0)}</div>
          <div className="etiqueta">de varianza usando el gasto previo de cada cliente</div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">4. Guardrail: bajas de comunicaciones</div>
          <div className="cifra malo">{pct(g.opt_out.control)} → {pct(g.opt_out.tratamiento)}</div>
          <div className="etiqueta">mora sin cambio significativo ({pp(g.mora_30_90d.diferencia, 2)})</div>
        </div>
      </div>
      <div className="nota">
        La campaña sube la activación, pero <strong>multiplica por {num(g.opt_out.tratamiento / g.opt_out.control, 1)} las
        bajas de comunicaciones</strong>.
        Antes de escalarla hay que saber a quién molesta: eso lo responde el uplift.
      </div>

      <h2>Cuando no hubo experimento</h2>
      <table>
        <thead>
          <tr><th>Escenario</th><th>Método</th><th className="num">Ingenuo</th><th className="num">Estimado</th><th className="num">IC 95%</th><th className="num">Real</th></tr>
        </thead>
        <tbody>
          <FilaMetodo escenario="B. Piloto regional (trx/mes)" metodo="Difference-in-Differences" f={trx}
            ingenuo={did.dos_por_dos.comparacion_ingenua_post} estimado={did.regresion.did}
            ic={[did.regresion.ic_inf, did.regresion.ic_sup]} verdad={did.verdad} />
          <FilaMetodo escenario="C. Elegidos por ejecutivos" metodo="Propensity score (IPW)"
            ingenuo={propensity.diferencia_ingenua} estimado={propensity.ipw.att}
            ic={[propensity.ipw.ic_inf, propensity.ipw.ic_sup]} verdad={propensity.verdad} />
          <FilaMetodo escenario="D. Recordatorio por SMS" metodo="Variables instrumentales (2SLS)"
            ingenuo={iv.comparacion_ingenua_por_aceptacion} estimado={iv.tsls.late}
            ic={[iv.tsls.ic_inf, iv.tsls.ic_sup]} verdad={iv.verdad} />
        </tbody>
      </table>
      <p className="etiqueta">✓ = el intervalo de confianza contiene el efecto real.</p>

      <h2>Piloto regional: tendencias paralelas</h2>
      <p>Norte y Sur transaccionan menos que el resto, pero se mueven igual hasta que llega la campaña.
        Comparar solo después diría que la campaña fue negativa ({trx(did.dos_por_dos.comparacion_ingenua_post)}).</p>
      <div className="tarjeta"><GraficoRegiones datos={regiones} /></div>

      <h3 style={{ marginTop: "1.5rem" }}>Efecto mes a mes (event study)</h3>
      <p className="etiqueta">Antes del mes 9 el efecto es cero; desde que arranca la campaña aparece y se mantiene.</p>
      <div className="tarjeta"><GraficoEventStudy datos={did.event_study} /></div>

      <h2>Selección por ejecutivos: balance de grupos</h2>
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
      <p className="etiqueta">Diferencia estandarizada de medias. Por debajo de 0.1, los grupos se consideran comparables.</p>
    </>
  );
}
