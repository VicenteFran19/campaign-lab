import Link from "next/link";
import Apuesta from "@/components/Apuesta";
import BarrasMercado from "@/components/BarrasMercado";
import Calculadora from "@/components/Calculadora";
import Comparador from "@/components/Comparador";
import Encoger from "@/components/Encoger";
import Escena from "@/components/Escena";
import NumeroAnimado from "@/components/NumeroAnimado";
import ResumenIA from "@/components/ResumenIA";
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

export default function Historia() {
  const v = meta.verdad;
  const ejecutivos = resumenEscenarios.find((e) => e.escenario === "C_ejecutivos");
  const ultimaFecha = mercado.map((d) => d.fecha_corte).sort().at(-1);
  const hoy = mercado.filter((d) => d.fecha_corte === ultimaFecha);
  const promedio = hoy[0]?.promedio_sistema;
  const { did, propensity, iv } = causal;
  const optOut = experimento.guardrails.opt_out;
  const val = uplift.validacion;
  const ingenuoPts = ejecutivos.diferencia_simple * 100;
  const realPts = v.C_ejecutivos.activacion * 100;

  return (
    <>
      {/* Hola */}
      <Escena alta centrada>
        <p className="frase">Hola.<br />Imagina que diriges marketing en un banco.</p>
        <p className="texto suave">
          Tienes que decidir si una campaña funcionó y a quién enviarla la próxima vez. Parece fácil.
        </p>
        <div className="bajar">Baja para empezar ↓</div>
      </Escena>

      {/* Mercado */}
      <Escena>
        <p className="frase-media">
          Tu banco compite en un mercado donde una tarjeta cobra entre{" "}
          <span className="ok">{num(hoy[0]?.tasa_anual_pct, 0)}%</span> y{" "}
          <span className="alerta">{num(hoy.at(-1)?.tasa_anual_pct, 0)}%</span> de interés al año.
        </p>
        <BarrasMercado datos={hoy} promedio={promedio} />
        <p className="etiqueta">Datos reales de la SBS al {ultimaFecha}, descargados automáticamente.</p>
      </Escena>

      {/* El reporte */}
      <Escena alta centrada>
        <p className="frase-media">
          Lanzas una campaña: una tarjeta con cashback, por app y SMS. Tus ejecutivos eligen a{" "}
          {entero(ejecutivos.tratados)} clientes.
        </p>
        <p className="texto suave">Tres meses después, llega el reporte:</p>
        <NumeroAnimado valor={ingenuoPts} prefijo="+" sufijo=" pts" className="gigante malo" />
        <p className="texto">de activación. Todos celebran.</p>
      </Escena>

      {/* Apuesta */}
      <Escena centrada>
        <p className="frase-media">¿Le crees?</p>
        <p className="texto suave">Antes de seguir, apuesta: ¿cuánto crees que subió <em>de verdad</em> por la campaña?</p>
        <Apuesta ingenuo={propensity.diferencia_ingenua} real={v.C_ejecutivos.activacion} />
      </Escena>

      {/* La verdad */}
      <Escena alta centrada>
        <p className="frase-media">La verdad es otra.</p>
        <Encoger desde={ingenuoPts} hasta={realPts} />
        <p className="texto">
          Los ejecutivos no eligieron al azar: escogieron a clientes con más ingresos y mejor score,
          que <strong>iban a activar igual</strong>. El reporte mezcló el efecto de la campaña con el
          de haber elegido bien.
        </p>
      </Escena>

      {/* Y no es lo único */}
      <Escena>
        <p className="frase-media">Y no es lo único que falla.</p>
        <div className="grilla">
          <div className="tarjeta">
            <div className="etiqueta">Para la siguiente ola, se envía a quien "más va a activar"</div>
            <div className="cifra malo">{pct(val.respuesta.mezcla_top.seguro ?? 0, 0)}</div>
            <div className="etiqueta">de esa lista activaba igual sin campaña: cashback regalado</div>
          </div>
          <div className="tarjeta">
            <div className="etiqueta">Y el gerente revisa el resultado cada mañana</div>
            <div className="cifra malo">{pct(experimento.peeking.falsos_positivos_mirando_cada_dia, 0)}</div>
            <div className="etiqueta">de campañas inútiles terminan declaradas "exitosas"</div>
          </div>
        </div>
        <p className="texto" style={{ marginTop: "2rem" }}>¿No te lo crees? Simúlalo tú:</p>
        <SimuladorPeeking />
      </Escena>

      {/* Giro */}
      <Escena alta centrada>
        <div className="giro">
          <p className="frase">Entonces,<br />¿cómo se hace bien?</p>
        </div>
      </Escena>

      {/* Diseñar */}
      <Escena>
        <p className="frase-media">Primero, se diseña antes de lanzar.</p>
        <p className="texto suave">
          ¿Cuántos clientes hacen falta para ver el efecto que esperas? ¿Cuánto cuesta dejar un grupo
          sin campaña? Juega con los números.
        </p>
        <Calculadora />
      </Escena>

      {/* Medir */}
      <Escena>
        <p className="frase-media">Después, se mide con un experimento.</p>
        <p className="texto suave">
          El 10% de los clientes, elegido al azar, no recibe la campaña. Así los dos grupos son
          comparables y la diferencia es el efecto real.
        </p>
        <div className="grilla">
          <div className="tarjeta"><div className="etiqueta">Efecto en activación</div><div className="cifra ok">{pp(experimento.activacion.diferencia)}</div><div className="etiqueta">el efecto real es {pp(v.A_experimento.activacion)}</div></div>
          <div className="tarjeta"><div className="etiqueta">Pero las bajas de comunicaciones</div><div className="cifra malo">×{num(optOut.tratamiento / optOut.control, 1)}</div><div className="etiqueta">{pct(optOut.control)} → {pct(optOut.tratamiento)}: un costo que nadie miraba</div></div>
        </div>
      </Escena>

      {/* Corregir */}
      <Escena>
        <p className="frase-media">Y cuando no se puede experimentar, se corrige.</p>
        <p className="texto suave">Cada situación tiene su método. Actívalo y mira cómo el punto cae sobre la verdad.</p>
        <div style={{ display: "grid", gap: "1rem", width: "100%" }}>
          <Comparador titulo="Los ejecutivos eligieron a dedo" metodo="Propensity score"
            situacion="Comparar elegidos contra no elegidos mezcla la campaña con el criterio de selección."
            explicacion="Se reponderan los no elegidos para que se parezcan a los elegidos en ingreso, score, segmento, edad y uso de app."
            ingenuo={propensity.diferencia_ingenua} corregido={propensity.ipw.att}
            ic={[propensity.ipw.ic_inf, propensity.ipw.ic_sup]} real={v.C_ejecutivos.activacion} />
          <Comparador titulo="Se lanzó solo en Norte y Sur" metodo="Difference-in-Differences"
            situacion="Esas regiones transaccionan menos que Lima: comparar después de la campaña dice que no sirvió."
            explicacion="Se compara cuánto cambió cada región, no su nivel. Lo que cambió igual en todas se descuenta."
            ingenuo={did.dos_por_dos.comparacion_ingenua_post} corregido={did.regresion.did}
            ic={[did.regresion.ic_inf, did.regresion.ic_sup]} real={did.verdad} unidad="trx" />
          <Comparador titulo="Un SMS al azar empujaba a aceptar" metodo="Variables instrumentales"
            situacion="Quien acepta la oferta ya estaba más interesado: comparar por aceptación engaña."
            explicacion="Se usa el SMS, que sí fue al azar, como palanca: el efecto en quienes aceptaron solo por el SMS."
            ingenuo={iv.comparacion_ingenua_por_aceptacion} corregido={iv.tsls.late}
            ic={[iv.tsls.ic_inf, iv.tsls.ic_sup]} real={v.D_recordatorio_sms.activacion} />
        </div>
      </Escena>

      {/* Elegir */}
      <Escena>
        <p className="frase-media">Al final, se elige a quién.</p>
        <p className="texto suave">
          No a quien más va a activar, sino a quien <strong>la campaña le cambia la decisión</strong>.
          Mueve el presupuesto.
        </p>
        <SliderPresupuesto curvas={uplift.curvas_esperadas} />
      </Escena>

      {/* IA */}
      <Escena>
        <p className="frase-media">Y la IA te lo resume, sin inventar nada.</p>
        <p className="texto suave">
          Un modelo de lenguaje redacta la decisión usando solo las cifras calculadas. Antes de
          publicarse, cada número se comprueba contra los datos: si uno no cuadra, no sale.
        </p>
        <ResumenIA resumen={resumen} />
      </Escena>

      {/* Cierre */}
      <Escena alta centrada>
        <p className="frase">¿Quieres hacerlo tú?</p>
        <p className="texto suave">
          El laboratorio te lleva paso a paso: diseñar, medir, corregir, elegir y decidir, con todo el
          detalle técnico.
        </p>
        <div>
          <Link href="/laboratorio" className="boton-grande">Entrar al laboratorio →</Link>
          <a href="#arquitectura" className="boton-secundario">Cómo está hecho</a>
        </div>
      </Escena>

      {/* Arquitectura */}
      <Escena id="arquitectura">
        <p className="frase-media">Cómo está hecho</p>
        <div className="arquitectura">
          <div className="paso"><strong>1. Ingesta</strong>Playwright descarga a diario las tasas de la SBS. Un generador crea los clientes con el efecto real conocido.</div>
          <div className="paso"><strong>2. Pipeline</strong>DuckDB en capas raw → clean → gold, con reglas de calidad que detienen todo si algo falla.</div>
          <div className="paso"><strong>3. Análisis</strong>A/B con CUPED y guardrails, DiD, propensity score, variables instrumentales y uplift con LightGBM.</div>
          <div className="paso"><strong>4. Narrativa con IA</strong>Un LLM redacta con las cifras calculadas; un verificador comprueba cada número antes de publicar.</div>
          <div className="paso"><strong>5. Web</strong>Next.js estático en Vercel: solo lee JSON ya calculados, sin servidor.</div>
        </div>
        <p className="etiqueta">Más de 50 tests automáticos validan cada pieza contra la verdad.</p>
      </Escena>
    </>
  );
}
