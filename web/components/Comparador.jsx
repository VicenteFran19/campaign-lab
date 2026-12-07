"use client";

import { useState } from "react";
import { num, pp } from "@/lib/formato";

const FORMATOS = {
  pp,
  trx: (x) => `${x >= 0 ? "+" : ""}${num(x)} trx/mes`,
};

// Muestra un método causal con un interruptor: comparación ingenua vs. método corregido, frente al efecto real.
export default function Comparador({ titulo, situacion, metodo, explicacion, ingenuo, corregido, ic, real, unidad = "pp" }) {
  const [corregir, setCorregir] = useState(false);
  const formato = FORMATOS[unidad];
  const valor = corregir ? corregido : ingenuo;
  const escala = Math.max(Math.abs(ingenuo), Math.abs(corregido), Math.abs(real), ic ? Math.abs(ic[1]) : 0) * 1.15;
  const pos = (x) => `${50 + (x / escala) * 50}%`;

  return (
    <div className="tarjeta interactivo">
      <h3>{titulo}</h3>
      <p className="etiqueta" style={{ marginTop: 0 }}>{situacion}</p>
      <div className="interruptor">
        <button className={!corregir ? "activo" : ""} onClick={() => setCorregir(false)}>Comparación ingenua</button>
        <button className={corregir ? "activo" : ""} onClick={() => setCorregir(true)}>{metodo}</button>
      </div>
      <div className="regla">
        <div className="regla-cero" style={{ left: pos(0) }} />
        {corregir && ic && (
          <div className="regla-ic" style={{ left: pos(ic[0]), width: `calc(${pos(ic[1])} - ${pos(ic[0])})` }} />
        )}
        <div className="regla-real" style={{ left: pos(real) }} title="Efecto real" />
        <div className={`regla-punto ${corregir ? "ok" : "malo"}`} style={{ left: pos(valor) }} />
      </div>
      <div className="leyenda">
        <span><i className={`punto ${corregir ? "ok" : "malo"}`} /> {corregir ? "Estimado" : "Ingenuo"}: <strong>{formato(valor)}</strong></span>
        <span><i className="punto real" /> Real: <strong>{formato(real)}</strong></span>
        {corregir && ic && <span className="etiqueta">IC 95%: [{formato(ic[0])}, {formato(ic[1])}]</span>}
      </div>
      {corregir && <p className="etiqueta" style={{ marginBottom: 0 }}>{explicacion}</p>}
    </div>
  );
}
