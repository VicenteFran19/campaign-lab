import Link from "next/link";

export const PASOS = [
  { slug: "disenar", titulo: "Diseña", resumen: "Cuántos clientes necesitas antes de lanzar." },
  { slug: "medir", titulo: "Mide", resumen: "Si la campaña funcionó, con un experimento." },
  { slug: "corregir", titulo: "Corrige", resumen: "Cómo medir cuando no hubo experimento." },
  { slug: "elegir", titulo: "Elige", resumen: "A quién enviarla: uplift contra el modelo clásico." },
  { slug: "decidir", titulo: "Decide", resumen: "La recomendación final, frente al mercado." },
];

// Marco común de cada paso del laboratorio: progreso, por qué estás aquí, contenido y siguiente paso.
export default function PasoLab({ paso, titulo, porque, aprendiste, children }) {
  const i = PASOS.findIndex((p) => p.slug === paso);
  const anterior = PASOS[i - 1];
  const siguiente = PASOS[i + 1];
  return (
    <>
      <nav className="pasos" aria-label="Pasos del laboratorio">
        {PASOS.map((p, j) => (
          <Link key={p.slug} href={`/laboratorio/${p.slug}`}
            className={`paso-link ${j < i ? "hecho" : ""} ${j === i ? "actual" : ""}`}>
            <b>Paso {j + 1}</b>{p.titulo}
          </Link>
        ))}
      </nav>
      <h1>{titulo}</h1>
      <p className="porque">{porque}</p>
      {children}
      <div className="aprendiste">
        <div>
          <div className="etiqueta">Lo que aprendiste</div>
          <div>{aprendiste}</div>
        </div>
        {siguiente ? (
          <Link href={`/laboratorio/${siguiente.slug}`} className="boton-grande">
            Paso {i + 2}: {siguiente.titulo} →
          </Link>
        ) : (
          <Link href="/" className="boton-grande">Volver a la historia</Link>
        )}
      </div>
      <div className="navegacion-pasos">
        {anterior ? <Link href={`/laboratorio/${anterior.slug}`}>← Paso {i}: {anterior.titulo}</Link> : <Link href="/laboratorio">← Inicio del laboratorio</Link>}
        <Link href="/">Historia</Link>
      </div>
    </>
  );
}
