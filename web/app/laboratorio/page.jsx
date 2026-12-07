import Link from "next/link";

export const metadata = { title: "Laboratorio · Campaign Lab" };

const HERRAMIENTAS = [
  ["/laboratorio/disenar", "Diseñar", "Calculadora completa de tamaño de muestra, poder y efecto mínimo detectable."],
  ["/laboratorio/medir", "Medir", "Resultados del A/B, CUPED, guardrails, métodos causales y balance de grupos."],
  ["/laboratorio/a-quien", "¿A quién?", "Curva Qini, validación de los modelos de uplift y efecto por segmento."],
  ["/laboratorio/mercado", "Mercado", "Tasas reales de tarjetas por banco y su evolución, extraídas de la SBS."],
];

export default function Laboratorio() {
  return (
    <>
      <h1>Laboratorio</h1>
      <p className="bajada">El detalle técnico detrás de la historia: todas las tablas, métricas y herramientas.</p>
      <div className="grilla">
        {HERRAMIENTAS.map(([href, titulo, texto]) => (
          <Link key={href} href={href} className="tarjeta"><h3>{titulo}</h3><span className="etiqueta">{texto}</span></Link>
        ))}
      </div>
    </>
  );
}
