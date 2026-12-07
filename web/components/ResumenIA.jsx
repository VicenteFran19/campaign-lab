"use client";

import { useEffect, useState } from "react";
import { useVisible } from "@/lib/useVisible";

// Muestra el resumen y "verifica" en vivo: cada cifra se ilumina y recibe su ✓ una tras otra.
function TextoConCifras({ texto, cifras, verificadas }) {
  const partes = [];
  let cursor = 0;
  for (const c of cifras) {
    if (c.inicio > cursor) partes.push(texto.slice(cursor, c.inicio));
    const hecha = verificadas.has(c.id);
    partes.push(
      <mark key={c.id} className={`cifra-ia ${hecha ? (c.ok ? "verificada" : "fallida") : ""}`}
        title={c.hecho ? `Respaldada por: ${c.hecho}` : "Sin respaldo"}>
        {texto.slice(c.inicio, c.fin)}{hecha && <sup>{c.ok ? "✓" : "✗"}</sup>}
      </mark>,
    );
    cursor = c.fin;
  }
  partes.push(texto.slice(cursor));
  return partes;
}

export default function ResumenIA({ resumen, detalle = false }) {
  const [ref, visible] = useVisible(0.3);
  const cifras = (resumen.verificacion?.cifras ?? []).map((c, i) => ({ ...c, id: i }));
  const [verificadas, setVerificadas] = useState(new Set());

  useEffect(() => {
    if (!visible) return;
    const timers = cifras.map((c, i) =>
      setTimeout(() => setVerificadas((s) => new Set(s).add(c.id)), 400 + i * 180));
    return () => timers.forEach(clearTimeout);
  }, [visible]); // eslint-disable-line react-hooks/exhaustive-deps

  const de = (seccion) => cifras.filter((c) => c.parrafo === seccion);
  const total = cifras.length;
  const hechas = verificadas.size;
  const terminado = hechas === total;
  const esIA = resumen.modo === "llm";

  return (
    <div ref={ref} className="tarjeta resumen-ia">
      <div className="resumen-cabecera">
        <span className={`sello ${esIA ? "ok" : "alerta"}`}>
          {esIA ? `Redactado por IA (${resumen.modelo})` : "Texto de plantilla"}
        </span>
        <span className={`sello ${terminado ? "ok" : ""}`}>
          {terminado ? `${total} de ${total} cifras verificadas ✓` : `Verificando cifras… ${hechas}/${total}`}
        </span>
      </div>
      <h3 className="resumen-titular"><TextoConCifras texto={resumen.titular} cifras={de("titular")} verificadas={verificadas} /></h3>
      {resumen.parrafos.map((p, i) => (
        <p key={i}><TextoConCifras texto={p} cifras={de(`parrafo_${i}`)} verificadas={verificadas} /></p>
      ))}
      <strong>Recomendaciones</strong>
      <ol>
        {resumen.recomendaciones.map((r, i) => (
          <li key={i}><TextoConCifras texto={r} cifras={de(`recomendacion_${i}`)} verificadas={verificadas} /></li>
        ))}
      </ol>
      {!esIA && resumen.motivo && <p className="etiqueta">Se usó la plantilla: {resumen.motivo}.</p>}
      {detalle && (
        <details>
          <summary className="etiqueta">Ver de dónde sale cada cifra</summary>
          <table>
            <thead><tr><th>Cifra en el texto</th><th>Hecho que la respalda</th><th className="num">Valor del hecho</th></tr></thead>
            <tbody>
              {cifras.map((c) => (
                <tr key={c.id}>
                  <td>{c.texto}</td>
                  <td>{c.hecho ?? <span className="malo">sin respaldo</span>}</td>
                  <td className="num">{c.hecho ? String(resumen.hechos[c.hecho]) : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      )}
    </div>
  );
}
