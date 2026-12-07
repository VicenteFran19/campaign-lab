"use client";

import { useState } from "react";
import { efectoMinimoDetectable, poder, tamanoMuestra } from "@/lib/estadistica";
import { entero, pct } from "@/lib/formato";

function Campo({ etiqueta, valor, onChange, paso, min, max, sufijo }) {
  return (
    <div>
      <label>{etiqueta}{sufijo ? ` (${sufijo})` : ""}</label>
      <input type="number" value={valor} step={paso} min={min} max={max}
        onChange={(e) => onChange(Number(e.target.value))} />
    </div>
  );
}

export default function Calculadora() {
  const [base, setBase] = useState(18);         // % de activación sin campaña
  const [efecto, setEfecto] = useState(2);      // puntos porcentuales esperados
  const [control, setControl] = useState(10);   // % de clientes en control
  const [alpha, setAlpha] = useState(5);
  const [poderObj, setPoderObj] = useState(80);
  const [disponibles, setDisponibles] = useState(100000);

  const valido = base > 0 && base < 100 && efecto > 0 && base + efecto < 100 && control > 0 && control < 100;
  const ratio = (100 - control) / control;
  const n = valido ? tamanoMuestra(base / 100, efecto / 100, alpha / 100, poderObj / 100, ratio) : null;
  const nC = Math.round(disponibles * control / 100);
  const nT = disponibles - nC;
  const poderReal = valido ? poder(base / 100, efecto / 100, nC, nT, alpha / 100) : null;
  const mde = valido ? efectoMinimoDetectable(base / 100, nC, nT, alpha / 100, poderObj / 100) : null;

  return (
    <div className="grilla" style={{ alignItems: "start" }}>
      <div className="tarjeta" style={{ display: "grid", gap: "0.8rem" }}>
        <Campo etiqueta="Activación sin campaña" sufijo="%" valor={base} onChange={setBase} paso={0.5} min={0.5} max={99} />
        <Campo etiqueta="Efecto esperado" sufijo="puntos" valor={efecto} onChange={setEfecto} paso={0.1} min={0.1} max={50} />
        <Campo etiqueta="Clientes en control" sufijo="%" valor={control} onChange={setControl} paso={1} min={1} max={99} />
        <Campo etiqueta="Clientes disponibles" valor={disponibles} onChange={setDisponibles} paso={1000} min={100} />
        <Campo etiqueta="Alpha (falso positivo)" sufijo="%" valor={alpha} onChange={setAlpha} paso={1} min={1} max={20} />
        <Campo etiqueta="Poder objetivo" sufijo="%" valor={poderObj} onChange={setPoderObj} paso={5} min={50} max={99} />
      </div>
      <div style={{ display: "grid", gap: "1rem" }}>
        {!valido && <div className="tarjeta malo">Revisa los valores: deben ser porcentajes válidos.</div>}
        {valido && (
          <>
            <div className="tarjeta">
              <div className="etiqueta">Clientes necesarios</div>
              <div className="cifra">{entero(n.nTotal)}</div>
              <div className="etiqueta">{entero(n.nControl)} en control · {entero(n.nTrat)} con campaña</div>
            </div>
            <div className="tarjeta">
              <div className="etiqueta">Con {entero(disponibles)} clientes disponibles</div>
              <div className={`cifra ${poderReal >= poderObj / 100 ? "ok" : "alerta"}`}>{pct(poderReal, 0)}</div>
              <div className="etiqueta">de probabilidad de detectar el efecto si existe</div>
            </div>
            <div className="tarjeta">
              <div className="etiqueta">Efecto mínimo detectable</div>
              <div className="cifra">{(mde * 100).toFixed(2)} pts</div>
              <div className="etiqueta">efectos más chicos que esto probablemente pasarán desapercibidos</div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
