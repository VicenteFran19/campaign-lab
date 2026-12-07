import { GraficoQini } from "@/components/Graficos";
import PasoLab from "@/components/PasoLab";
import SliderPresupuesto from "@/components/SliderPresupuesto";
import segmentos from "@/public/data/segmentos.json";
import uplift from "@/public/data/uplift.json";
import { entero, pct, pp } from "@/lib/formato";

export const metadata = { title: "Paso 4: Elige · Campaign Lab" };

const NOMBRES = { aleatorio: "Al azar", respuesta: "Modelo clásico (respuesta)", s_learner: "S-learner", t_learner: "T-learner", x_learner: "X-learner" };

export default function Elegir() {
  const v = uplift.validacion;
  const fiables = segmentos.filter((s) => s.clientes_control >= 200);
  return (
    <PasoLab paso="elegir" titulo="Elige a quién enviarla"
      porque="La campaña funciona, pero molesta a algunos clientes y a otros no les cambia nada. El modelo clásico elige a quien más va a activar; el uplift elige a quien la campaña le cambia la decisión."
      aprendiste={<>El uplift (S-learner) captura el <strong>{pct(v.s_learner.pct_del_oraculo, 0)}</strong> del máximo posible; el modelo clásico, el {pct(v.respuesta.pct_del_oraculo, 0)}, y gasta el {pct(v.respuesta.mezcla_top.seguro, 0)} en clientes que activaban igual. Con esto ya se puede decidir.</>}>
      <h2>Prueba con tu presupuesto</h2>
      <SliderPresupuesto curvas={uplift.curvas_esperadas} />

      <h2>Curva Qini (lo que se vería con datos reales)</h2>
      <p>Activaciones extra observadas en el grupo de prueba al contactar al top-k% de cada modelo. Con solo ~3 mil clientes de control es ruidosa: por eso se valida también contra el efecto real.</p>
      <div className="tarjeta"><GraficoQini curvas={uplift.curvas_qini} /></div>

      <h2>Validación contra el efecto real</h2>
      <table>
        <thead><tr><th>Modelo (top 30%)</th><th className="num">% del máximo</th><th className="num">Persuadibles</th><th className="num">Seguros</th><th className="num">Perros dormidos</th></tr></thead>
        <tbody>
          {Object.entries(NOMBRES).map(([m, n]) => (
            <tr key={m}>
              <td>{m === "s_learner" ? <strong>{n}</strong> : n}</td>
              <td className={`num ${m === "s_learner" ? "ok" : ""}`}>{pct(v[m].pct_del_oraculo, 0)}</td>
              <td className="num">{v[m].mezcla_top ? pct(v[m].mezcla_top.persuadible ?? 0, 0) : "—"}</td>
              <td className={`num ${(v[m].mezcla_top?.seguro ?? 0) > 0.2 ? "malo" : ""}`}>{v[m].mezcla_top ? pct(v[m].mezcla_top.seguro ?? 0, 0) : "—"}</td>
              <td className="num">{v[m].mezcla_top ? pct(v[m].mezcla_top.perro_dormido ?? 0, 0) : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2>Efecto observado por segmento</h2>
      <p className="etiqueta">Segmentos con al menos 200 clientes en control.</p>
      <table>
        <thead><tr><th>Segmento</th><th>Edad</th><th>Usa app</th><th className="num">Clientes</th><th className="num">Con campaña</th><th className="num">Sin campaña</th><th className="num">Efecto</th></tr></thead>
        <tbody>
          {fiables.map((s) => (
            <tr key={`${s.segmento}-${s.rango_edad}-${s.usa_app}`}>
              <td>{s.segmento}</td><td>{s.rango_edad}</td><td>{s.usa_app ? "Sí" : "No"}</td>
              <td className="num">{entero(s.clientes)}</td><td className="num">{pct(s.activacion_campana)}</td>
              <td className="num">{pct(s.activacion_control)}</td>
              <td className={`num ${s.efecto_observado > 0 ? "ok" : "malo"}`}>{pp(s.efecto_observado)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </PasoLab>
  );
}
