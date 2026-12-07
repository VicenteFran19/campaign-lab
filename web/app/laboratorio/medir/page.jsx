import PasoLab from "@/components/PasoLab";
import experimento from "@/public/data/experimento.json";
import meta from "@/public/data/meta.json";
import { num, pct, pp } from "@/lib/formato";

export const metadata = { title: "Paso 2: Mide · Campaign Lab" };

function FilaMetrica({ nombre, r, rol }) {
  const sig = r.p_valor < 0.05;
  return (
    <tr>
      <td>{nombre}</td><td>{rol}</td>
      <td className="num">{pct(r.control)}</td><td className="num">{pct(r.tratamiento)}</td>
      <td className={`num ${sig ? (rol === "Guardrail" ? "malo" : "ok") : ""}`}>{pp(r.diferencia, 2)}</td>
      <td className="num">[{pp(r.ic_inf, 2)}, {pp(r.ic_sup, 2)}]</td>
      <td className="num">{r.p_valor < 0.001 ? "< 0.001" : num(r.p_valor, 3)}</td>
    </tr>
  );
}

export default function Medir() {
  const a = experimento.activacion;
  const g = experimento.guardrails;
  const f = experimento.facturacion_cuped;
  const veces = g.opt_out.tratamiento / g.opt_out.control;
  return (
    <PasoLab paso="medir" titulo="Mide con el experimento"
      porque="La campaña ya corrió: 90% de los clientes la recibió y 10%, elegido al azar, no. Como el reparto fue al azar, los dos grupos son comparables. Toca leer los resultados en el orden correcto."
      aprendiste={<>La campaña funciona: <strong>{pp(a.diferencia)}</strong> de activación (real: {pp(meta.verdad.A_experimento.activacion)}). Pero las bajas de comunicaciones se multiplican por <strong>{num(veces, 1)}</strong>. ¿Y si no hubiéramos tenido experimento? Eso es lo siguiente.</>}>
      <h2>1. ¿El reparto salió como se diseñó?</h2>
      <p>Si el control no es cercano al 10%, algo se rompió en la asignación y no se confía en nada más (Sample Ratio Mismatch).</p>
      <div className="tarjeta">
        <span className={`cifra ${experimento.srm.ok ? "ok" : "malo"}`}>{experimento.srm.ok ? "Correcto" : "Roto"}</span>
        <span className="etiqueta"> · {pct(experimento.srm.prop_control_observada, 2)} en control · p = {num(experimento.srm.p_valor, 3)}</span>
      </div>

      <h2>2. Métrica principal y guardrails</h2>
      <p>La principal es la que quieres mejorar. Los guardrails son las que <strong>no deben empeorar</strong>.</p>
      <table>
        <thead><tr><th>Métrica</th><th>Rol</th><th className="num">Control</th><th className="num">Campaña</th><th className="num">Diferencia</th><th className="num">IC 95%</th><th className="num">p</th></tr></thead>
        <tbody>
          <FilaMetrica nombre="Activación a 90 días" r={a} rol="Principal" />
          <FilaMetrica nombre="Bajas de comunicaciones" r={g.opt_out} rol="Guardrail" />
          <FilaMetrica nombre="Mora 30+ a 90 días" r={g.mora_30_90d} rol="Guardrail" />
        </tbody>
      </table>

      <h2>3. Más precisión con CUPED</h2>
      <p>Parte de la diferencia entre clientes ya existía antes de la campaña. CUPED la descuenta usando el gasto previo de cada cliente: mismo efecto, intervalo más angosto, sin necesitar más clientes.</p>
      <div className="grilla">
        <div className="tarjeta"><div className="etiqueta">Facturación: reducción de varianza</div><div className="cifra ok">{pct(f.reduccion_varianza, 0)}</div></div>
        <div className="tarjeta"><div className="etiqueta">Activación: reducción de varianza</div><div className="cifra">{pct(experimento.activacion_cuped.reduccion_varianza, 0)}</div><div className="etiqueta">el gasto previo casi no predice si alguien activa una tarjeta nueva</div></div>
      </div>
    </PasoLab>
  );
}
