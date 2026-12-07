import Link from "next/link";
import Apuesta from "@/components/Apuesta";
import Calculadora from "@/components/Calculadora";
import Comparador from "@/components/Comparador";
import { GraficoMercado } from "@/components/Graficos";
import SimuladorPeeking from "@/components/SimuladorPeeking";
import SliderPresupuesto from "@/components/SliderPresupuesto";
import causal from "@/public/data/causal.json";
import experimento from "@/public/data/experimento.json";
import mercado from "@/public/data/mercado_tarjetas.json";
import meta from "@/public/data/meta.json";
import resumen from "@/public/data/resumen.json";
import resumenEscenarios from "@/public/data/resumen_escenarios.json";
import uplift from "@/public/data/uplift.json";
import { entero, num, pct, pp } from "@/lib/formato";

function Acto({ id, numero, titulo, bajada, children }) {
  return (
    <section className="acto" id={id}>
      <div className="acto-numero">Acto {numero}</div>
      <h2>{titulo}</h2>
      <p className="bajada">{bajada}</p>
      {children}
    </section>
  );
}

function Capitulo({ id, numero, titulo, children }) {
  return (
    <div className="capitulo" id={id}>
      <h3><span className="capitulo-numero">{numero}.</span>{titulo}</h3>
      {children}
    </div>
  );
}

export default function Historia() {
  const v = meta.verdad;
  const ejecutivos = resumenEscenarios.find((e) => e.escenario === "C_ejecutivos");
  const ultimaFecha = mercado.map((d) => d.fecha_corte).sort().at(-1);
  const hoy = mercado.filter((d) => d.fecha_corte === ultimaFecha);
  const promedio = hoy[0]?.promedio_sistema;
  const { did, propensity, iv } = causal;
  const balance = propensity.balance_antes;
  const optOut = experimento.guardrails.opt_out;
  const val = uplift.validacion;

  return (
    <>
      <h1>¿La campaña funcionó, o habría pasado igual?</h1>
      <p className="bajada">
        Una historia sobre cómo decide un banco a quién enviarle una oferta, por qué los reportes
        de siempre engañan, y cómo medirlo bien.
      </p>
      <nav className="indice">
        <a href="#acto-1">1 · De qué hablamos</a>
        <a href="#acto-2">2 · Qué se hace hoy</a>
        <a href="#acto-3">3 · La solución</a>
        <a href="#arquitectura">Cómo está hecho</a>
      </nav>

      {/* ------------------------------------------------------------------ */}
      <Acto id="acto-1" numero={1} titulo="De qué hablamos"
        bajada="Un banco quiere ganar clientes de tarjeta de crédito en un mercado muy disputado.">
        <Capitulo id="mercado" numero={1} titulo="El mercado">
          <p className="texto">
            En el Perú, una tarjeta de crédito de consumo cobra en promedio <strong>{num(promedio)}%</strong> de
            interés al año. Pero la diferencia entre bancos es enorme: desde {num(hoy[0]?.tasa_anual_pct)}%
            en {hoy[0]?.banco} hasta {num(hoy.at(-1)?.tasa_anual_pct)}% en {hoy.at(-1)?.banco}.
          </p>
          <div className="tarjeta"><GraficoMercado datos={hoy} promedio={promedio} /></div>
          <p className="etiqueta">Datos reales de la SBS al {ultimaFecha}, extraídos automáticamente.</p>
        </Capitulo>

        <Capitulo id="campana" numero={2} titulo="La campaña">
          <p className="texto">
            El <strong>Banco Andino</strong> (ficticio) tiene {entero(ejecutivos.clientes)} clientes sin su
            tarjeta. Para ganarlos lanza una oferta con cashback, por app y SMS. Antes de gastar más, el
            directorio pregunta dos cosas:
          </p>
          <div className="grilla">
            <div className="tarjeta"><h3>¿Funcionó?</h3><span className="etiqueta">¿Cuántas activaciones causó la campaña, y cuántas habrían ocurrido igual?</span></div>
            <div className="tarjeta"><h3>¿A quién enviarla?</h3><span className="etiqueta">¿A qué clientes les cambia la decisión, y a cuáles conviene no molestar?</span></div>
          </div>
          <div className="nota">
            Los clientes son sintéticos y <strong>el efecto real de la campaña es conocido</strong>. Eso
            permite algo imposible en la vida real: comprobar qué método acierta y cuál engaña.
          </div>
        </Capitulo>
      </Acto>

      {/* ------------------------------------------------------------------ */}
      <Acto id="acto-2" numero={2} titulo="Qué se hace hoy"
        bajada="La forma habitual de medir y decidir. Parece razonable; veamos qué pasa.">
        <Capitulo id="reporte" numero={3} titulo="El reporte">
          <p className="texto">
            Los ejecutivos eligieron a {entero(ejecutivos.tratados)} clientes para la campaña. A los 90
            días, el {pct(ejecutivos.activacion_tratados)} de ellos activó la tarjeta, contra solo
            el {pct(ejecutivos.activacion_no_tratados)} del resto. El reporte al directorio dice:
            <strong> "la campaña subió la activación {pp(ejecutivos.diferencia_simple)}"</strong>.
          </p>
          <Apuesta ingenuo={propensity.diferencia_ingenua} real={v.C_ejecutivos.activacion} />
        </Capitulo>

        <Capitulo id="trampa" numero={4} titulo="La trampa">
          <p className="texto">
            Los ejecutivos no eligieron al azar: prefirieron a clientes con más ingresos, mejor score y del
            segmento preferente. Esos clientes <strong>ya activaban más sin campaña</strong>. El reporte
            mezcla el efecto de la campaña con el efecto de haber elegido bien.
          </p>
          <div className="grilla">
            <div className="tarjeta"><div className="etiqueta">Diferencia en ingresos</div><div className="cifra malo">{num(balance.log_ingreso, 2)}</div><div className="etiqueta">desviaciones estándar</div></div>
            <div className="tarjeta"><div className="etiqueta">Diferencia en score</div><div className="cifra malo">{num(balance.score_riesgo, 2)}</div><div className="etiqueta">desviaciones estándar</div></div>
            <div className="tarjeta"><div className="etiqueta">Diferencia en segmento preferente</div><div className="cifra malo">{num(balance.seg_preferente, 2)}</div><div className="etiqueta">desviaciones estándar (aceptable: menos de 0.1)</div></div>
          </div>
        </Capitulo>

        <Capitulo id="desperdicio" numero={5} titulo="El desperdicio">
          <p className="texto">
            Para la siguiente ola, el equipo usa el modelo de siempre: enviar la oferta a quienes
            <strong> más probabilidad tienen de activar</strong>. Suena lógico, pero esa lista está llena de
            clientes que iban a activar de todos modos.
          </p>
          <div className="grilla">
            <div className="tarjeta"><div className="etiqueta">De la selección del modelo clásico</div><div className="cifra malo">{pct(val.respuesta.mezcla_top.seguro ?? 0, 0)}</div><div className="etiqueta">activaba igual sin campaña: cashback regalado</div></div>
            <div className="tarjeta"><div className="etiqueta">Activaciones extra logradas</div><div className="cifra">{pct(val.respuesta.pct_del_oraculo, 0)}</div><div className="etiqueta">del máximo posible con el mismo presupuesto</div></div>
          </div>
        </Capitulo>

        <Capitulo id="ansiedad" numero={6} titulo="La ansiedad">
          <p className="texto">
            Mientras corre la campaña, el gerente revisa el resultado cada mañana. El día que aparece
            "significativo", se corta y se celebra. ¿Qué tan seguido eso es un espejismo?
          </p>
          <SimuladorPeeking />
        </Capitulo>
      </Acto>

      {/* ------------------------------------------------------------------ */}
      <Acto id="acto-3" numero={3} titulo="La solución"
        bajada="Diseñar antes de lanzar, medir con método y elegir por el efecto, no por la probabilidad.">
        <Capitulo id="disenar" numero={7} titulo="Diseñar antes de lanzar">
          <p className="texto">
            Antes de enviar una sola oferta: ¿cuántos clientes hacen falta para detectar el efecto que
            esperamos? ¿Y cuánto cuesta dejar un grupo sin campaña?
          </p>
          <Calculadora />
        </Capitulo>

        <Capitulo id="medir" numero={8} titulo="Medir bien">
          <p className="texto">
            Con un experimento (90% recibe la campaña y 10% elegido al azar no), los grupos son
            comparables y la diferencia es el efecto real.
          </p>
          <div className="grilla">
            <div className="tarjeta"><div className="etiqueta">Reparto de grupos (SRM)</div><div className={`cifra ${experimento.srm.ok ? "ok" : "malo"}`}>{experimento.srm.ok ? "Correcto" : "Roto"}</div><div className="etiqueta">{pct(experimento.srm.prop_control_observada, 2)} en control</div></div>
            <div className="tarjeta"><div className="etiqueta">Efecto en activación</div><div className="cifra ok">{pp(experimento.activacion.diferencia)}</div><div className="etiqueta">IC 95% [{pp(experimento.activacion.ic_inf)}, {pp(experimento.activacion.ic_sup)}] · real {pp(v.A_experimento.activacion)}</div></div>
            <div className="tarjeta"><div className="etiqueta">Guardrail: bajas de comunicaciones</div><div className="cifra malo">×{num(optOut.tratamiento / optOut.control, 1)}</div><div className="etiqueta">{pct(optOut.control)} → {pct(optOut.tratamiento)}</div></div>
          </div>
          <div className="nota">
            La campaña funciona, pero tiene un costo escondido: las bajas de comunicaciones se multiplican
            por {num(optOut.tratamiento / optOut.control, 1)}. Un cliente que se da de baja ya no recibe
            ninguna oferta futura.
          </div>
        </Capitulo>

        <Capitulo id="sin-experimento" numero={9} titulo="Cuando no se puede experimentar">
          <p className="texto">
            No siempre hay experimento. Cada situación tiene un método que separa el efecto de la campaña
            de todo lo demás. Activa el método y compáralo con el efecto real.
          </p>
          <div style={{ display: "grid", gap: "1rem" }}>
            <Comparador titulo="Los ejecutivos eligieron a dedo" metodo="Propensity score"
              situacion="Comparar elegidos contra no elegidos mezcla la campaña con el criterio de selección."
              explicacion="Se reponderan los no elegidos para que se parezcan a los elegidos en ingreso, score, segmento, edad y uso de app."
              ingenuo={propensity.diferencia_ingenua} corregido={propensity.ipw.att}
              ic={[propensity.ipw.ic_inf, propensity.ipw.ic_sup]} real={v.C_ejecutivos.activacion} />
            <Comparador titulo="Se lanzó solo en Norte y Sur" metodo="Difference-in-Differences"
              situacion="Esas regiones transaccionan menos que Lima: comparar después de la campaña dice que no sirvió."
              explicacion="Se compara cuánto cambió cada región (antes contra después), no su nivel. Lo que cambió igual en todas se descuenta."
              ingenuo={did.dos_por_dos.comparacion_ingenua_post} corregido={did.regresion.did}
              ic={[did.regresion.ic_inf, did.regresion.ic_sup]} real={did.verdad} unidad="trx" />
            <Comparador titulo="Un SMS al azar empujaba a aceptar" metodo="Variables instrumentales"
              situacion="Quien acepta la oferta ya estaba más interesado: comparar por aceptación engaña."
              explicacion="Se usa el SMS, que sí fue al azar, como palanca: el efecto en quienes aceptaron solo por el SMS."
              ingenuo={iv.comparacion_ingenua_por_aceptacion} corregido={iv.tsls.late}
              ic={[iv.tsls.ic_inf, iv.tsls.ic_sup]} real={v.D_recordatorio_sms.activacion} />
          </div>
        </Capitulo>

        <Capitulo id="a-quien" numero={10} titulo="Elegir a quién">
          <p className="texto">
            El modelo de <strong>uplift</strong> no pregunta "¿quién va a activar?", sino
            <strong> "¿a quién le cambia la decisión la campaña?"</strong>. Mueve el presupuesto y mira
            cuántas activaciones extra consigue cada estrategia.
          </p>
          <SliderPresupuesto curvas={uplift.curvas_esperadas} />
        </Capitulo>

        <Capitulo id="decision" numero={11} titulo="La decisión">
          <div className="tarjeta">
            <div style={{ marginBottom: "0.75rem" }}>
              {resumen.modo === "llm" && resumen.verificado ? (
                <span className="sello ok">Redactado por IA · {resumen.verificacion.cifras_verificadas} de {resumen.verificacion.cifras_totales} cifras verificadas ✓</span>
              ) : resumen.modo === "llm" ? (
                <span className="sello alerta">Redactado por IA · sin verificar</span>
              ) : (
                <span className="sello alerta">Texto de plantilla</span>
              )}
            </div>
            <h3 style={{ fontSize: "1.25rem" }}>{resumen.titular}</h3>
            {resumen.parrafos.map((p, i) => <p key={i}>{p}</p>)}
            <strong>Recomendaciones</strong>
            <ol>{resumen.recomendaciones.map((r, i) => <li key={i}>{r}</li>)}</ol>
          </div>
        </Capitulo>
      </Acto>

      {/* ------------------------------------------------------------------ */}
      <section className="acto" id="arquitectura">
        <div className="acto-numero">Detrás de escena</div>
        <h2>Cómo está hecho</h2>
        <div className="arquitectura">
          <div className="paso"><strong>1. Ingesta</strong>Playwright descarga a diario las tasas de la SBS. Un generador crea los clientes con el efecto real conocido.</div>
          <div className="paso"><strong>2. Pipeline</strong>DuckDB en capas raw → clean → gold, con reglas de calidad que detienen todo si algo falla.</div>
          <div className="paso"><strong>3. Análisis</strong>A/B con CUPED y guardrails, DiD, propensity score, variables instrumentales y uplift con LightGBM.</div>
          <div className="paso"><strong>4. Narrativa</strong>Un texto se redacta solo con las cifras calculadas, y cada número se verifica antes de publicar.</div>
          <div className="paso"><strong>5. Web</strong>Next.js estático en Vercel: solo lee JSON ya calculados, sin servidor.</div>
        </div>
        <p className="etiqueta">
          Más de 40 tests automáticos validan cada pieza contra la verdad.{" "}
          <Link href="/laboratorio">Ver el detalle técnico en el Laboratorio</Link>.
        </p>
      </section>
    </>
  );
}
