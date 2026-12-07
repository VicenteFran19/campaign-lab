"use client";

import { useState } from "react";
import { pp } from "@/lib/formato";

// El lector apuesta cuánto cree que la campaña subió la activación, antes de ver el efecto real.
export default function Apuesta({ ingenuo, real }) {
  const [apuesta, setApuesta] = useState(10);
  const [revelado, setRevelado] = useState(false);
  const max = Math.ceil(ingenuo * 100) + 2;
  const error = Math.abs(apuesta / 100 - real);

  return (
    <div className="tarjeta interactivo">
      <label htmlFor="apuesta">¿Cuánto crees que la campaña subió realmente la activación?</label>
      <div className="fila-slider">
        <input id="apuesta" type="range" min={0} max={max} step={0.5} value={apuesta}
          onChange={(e) => { setApuesta(Number(e.target.value)); setRevelado(false); }} />
        <strong className="cifra-chica">+{apuesta.toFixed(1)} pts</strong>
      </div>
      {!revelado ? (
        <button className="boton" onClick={() => setRevelado(true)}>Revelar el efecto real</button>
      ) : (
        <div className="barras">
          {[
            ["Reporte del gerente", ingenuo, "malo"],
            ["Tu apuesta", apuesta / 100, "suave"],
            ["Efecto real", real, "ok"],
          ].map(([nombre, valor, clase]) => (
            <div key={nombre} className="barra-fila">
              <span className="barra-nombre">{nombre}</span>
              <div className="barra-pista">
                <div className={`barra ${clase}`} style={{ width: `${Math.min(100, (valor / (max / 100)) * 100)}%` }} />
              </div>
              <span className="barra-valor">{pp(valor)}</span>
            </div>
          ))}
          <p className="etiqueta">
            {error < 0.01 ? "¡Casi exacto! Desconfiaste del reporte, y con razón." :
              apuesta / 100 > real ? "Como casi todos, le creíste demasiado al reporte." :
              "Fuiste más pesimista que la realidad."}
          </p>
        </div>
      )}
    </div>
  );
}
