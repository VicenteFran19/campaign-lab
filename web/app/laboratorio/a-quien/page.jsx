import { GraficoQini } from "@/components/Graficos";
import segmentos from "@/public/data/segmentos.json";
import uplift from "@/public/data/uplift.json";
import { entero, pct, pp } from "@/lib/formato";

export const metadata = { title: "¿A quién enviar la campaña? · Campaign Lab" };

const NOMBRES = { aleatorio: "Al azar", respuesta: "Modelo de respuesta", s_learner: "S-learner", t_learner: "T-learner", x_learner: "X-learner" };

export default function AQuien() {
  const v = uplift.validacion;
  const fiables = segmentos.filter((s) => s.clientes_control >= 200);
  return (
    <>
      <h1>¿A quién enviar la campaña?</h1>
      <p className="bajada">
        No a quien más va a activar, sino a quien <strong>la campaña le cambia la decisión</strong>.
      </p>

      <h2>Curva Qini</h2>
      <p>Activaciones extra (las que no habrían ocurrido sin campaña) según a qué porcentaje de clientes
        se contacta, ordenados por cada modelo. Mientras más rápido sube, mejor elige.</p>
      <div className="tarjeta"><GraficoQini curvas={uplift.curvas_qini} /></div>

      <h2>Validación contra el efecto real</h2>
      <p>Enviando la campaña al 30% de clientes que cada modelo prioriza:</p>
      <table>
        <thead>
          <tr><th>Modelo</th><th className="num">% del máximo posible</th><th className="num">Persuadibles</th><th className="num">"Seguros" (activaban igual)</th><th className="num">"Perros dormidos"</th></tr>
        </thead>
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
      <div className="nota">
        El modelo clásico gasta un {pct(v.respuesta.mezcla_top.seguro, 0)} de la campaña en clientes
        que iban a activar de todos modos. El S-learner casi no los elige y captura el{" "}
        {pct(v.s_learner.pct_del_oraculo, 0)} del máximo posible. El T-learner y el X-learner quedan
        atrás porque el grupo control (10%) es chico para entrenar un modelo propio.
      </div>

      <h2>Efecto observado por segmento</h2>
      <p className="etiqueta">Experimento A. Solo segmentos con al menos 200 clientes en control.</p>
      <table>
        <thead>
          <tr><th>Segmento</th><th>Edad</th><th>Usa app</th><th className="num">Clientes</th><th className="num">Con campaña</th><th className="num">Sin campaña</th><th className="num">Efecto</th></tr>
        </thead>
        <tbody>
          {fiables.map((s) => (
            <tr key={`${s.segmento}-${s.rango_edad}-${s.usa_app}`}>
              <td>{s.segmento}</td><td>{s.rango_edad}</td><td>{s.usa_app ? "Sí" : "No"}</td>
              <td className="num">{entero(s.clientes)}</td>
              <td className="num">{pct(s.activacion_campana)}</td>
              <td className="num">{pct(s.activacion_control)}</td>
              <td className={`num ${s.efecto_observado > 0 ? "ok" : "malo"}`}>{pp(s.efecto_observado)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
