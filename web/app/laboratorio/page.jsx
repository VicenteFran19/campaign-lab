import Link from "next/link";
import { PASOS } from "@/components/PasoLab";

export const metadata = { title: "Laboratorio · Campaign Lab" };

export default function Laboratorio() {
  return (
    <>
      <h1>Laboratorio: hazlo tú</h1>
      <p className="porque">
        Eres el analista del Banco Andino. Te piden lanzar la campaña de la tarjeta con cashback, medir
        si funcionó y recomendar qué hacer. Vas a recorrer el mismo camino que haría un equipo de
        datos, en cinco pasos, con todo el detalle técnico.
      </p>
      <div style={{ display: "grid", gap: "0.75rem" }}>
        {PASOS.map((p, i) => (
          <Link key={p.slug} href={`/laboratorio/${p.slug}`} className="tarjeta">
            <h3>Paso {i + 1} · {p.titulo}</h3>
            <span className="etiqueta">{p.resumen}</span>
          </Link>
        ))}
      </div>
      <Link href="/laboratorio/disenar" className="boton-grande">Empezar por el paso 1 →</Link>
    </>
  );
}
