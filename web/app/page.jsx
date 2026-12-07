import Link from "next/link";
import causal from "@/public/data/causal.json";
import experimento from "@/public/data/experimento.json";
import meta from "@/public/data/meta.json";
import uplift from "@/public/data/uplift.json";
import { num, pct, pp } from "@/lib/formato";

function Escenario({ titulo, metodo, ingenuo, estimado, verdad, unidad = "pp" }) {
  const f = unidad === "pp" ? pp : (x) => `${x >= 0 ? "+" : ""}${num(x)} trx/mes`;
  return (
    <div className="tarjeta">
      <h3>{titulo}</h3>
      <div className="etiqueta">{metodo}</div>
      <p style={{ margin: "0.75rem 0 0.25rem" }}>
        <span className="etiqueta">Comparación ingenua </span>
        <strong className="malo">{f(ingenuo)}</strong>
      </p>
      <p style={{ margin: "0.25rem 0" }}>
        <span className="etiqueta">Estimado </span>
        <strong className="ok">{f(estimado)}</strong>
      </p>
      <p style={{ margin: "0.25rem 0" }}>
        <span className="etiqueta">Efecto real </span>
        <strong>{f(verdad)}</strong>
      </p>
    </div>
  );
}

export default function Inicio() {
  const v = meta.verdad;
  const s = uplift.validacion;
  return (
    <>
      <h1>Decide campañas bancarias con evidencia, no con intuición.</h1>
      <p className="bajada">
        El Banco Andino lanzó una campaña de tarjeta de crédito con cashback. Las activaciones
        subieron. ¿Fue la campaña, o habría pasado igual? ¿Y a quién conviene enviarla la próxima vez?
      </p>
      <p className="bajada">
        Los clientes son sintéticos y <strong>el efecto real de la campaña es conocido</strong>: así
        se puede comprobar qué método acierta y cuál engaña.
      </p>

      <h2>Cuatro formas de lanzar la misma campaña</h2>
      <div className="grilla">
        <Escenario titulo="A. Experimento" metodo="A/B con 10% de control"
          ingenuo={experimento.activacion.diferencia} estimado={experimento.activacion.diferencia}
          verdad={v.A_experimento.activacion} />
        <Escenario titulo="B. Piloto en Norte y Sur" metodo="Difference-in-Differences" unidad="trx"
          ingenuo={causal.did.dos_por_dos.comparacion_ingenua_post} estimado={causal.did.regresion.did}
          verdad={causal.did.verdad} />
        <Escenario titulo="C. Elegidos por ejecutivos" metodo="Propensity score (IPW)"
          ingenuo={causal.propensity.diferencia_ingenua} estimado={causal.propensity.ipw.att}
          verdad={causal.propensity.verdad} />
        <Escenario titulo="D. Recordatorio por SMS" metodo="Variables instrumentales (2SLS)"
          ingenuo={causal.iv.comparacion_ingenua_por_aceptacion} estimado={causal.iv.tsls.late}
          verdad={causal.iv.verdad} />
      </div>

      <div className="nota">
        En el escenario C, comparar directo dice que la campaña sube la activación{" "}
        <strong>{pp(causal.propensity.diferencia_ingenua)}</strong>. El efecto real es{" "}
        <strong>{pp(causal.propensity.verdad)}</strong>: los ejecutivos eligieron a clientes que
        iban a activar de todos modos.
      </div>

      <h2>¿A quién enviarla?</h2>
      <div className="grilla">
        <div className="tarjeta">
          <div className="etiqueta">Modelo clásico de respuesta</div>
          <div className="cifra">{pct(s.respuesta.pct_del_oraculo, 0)}</div>
          <div className="etiqueta">del máximo posible · {pct(s.respuesta.mezcla_top.seguro ?? 0, 0)} de su selección activaba igual</div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">Modelo de uplift (S-learner)</div>
          <div className="cifra ok">{pct(s.s_learner.pct_del_oraculo, 0)}</div>
          <div className="etiqueta">del máximo posible · {pct(s.s_learner.mezcla_top.seguro ?? 0, 0)} de su selección activaba igual</div>
        </div>
      </div>

      <h2>Explora</h2>
      <div className="grilla">
        <Link href="/disenar" className="tarjeta"><h3>Diseñar</h3><span className="etiqueta">Calculadora de tamaño de muestra y poder</span></Link>
        <Link href="/medir" className="tarjeta"><h3>Medir</h3><span className="etiqueta">A/B, CUPED, guardrails y métodos causales</span></Link>
        <Link href="/a-quien" className="tarjeta"><h3>¿A quién?</h3><span className="etiqueta">Uplift, curva Qini y segmentos</span></Link>
        <Link href="/mercado" className="tarjeta"><h3>Mercado</h3><span className="etiqueta">Tasas reales de tarjetas por banco (SBS)</span></Link>
      </div>
    </>
  );
}