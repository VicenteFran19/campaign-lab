"use client";

import { useState } from "react";
import { entero } from "@/lib/formato";

// ¿Cuántas activaciones extra consigo según a qué % de una cartera de 100 mil clientes contacto, y con qué modelo?
export default function SliderPresupuesto({ curvas }) {
  const [pctContacto, setPctContacto] = useState(20);
  const i = pctContacto; // las curvas vienen en pasos de 1%
  const modelos = [
    ["Al azar", curvas.aleatorio[i], "suave"],
    ["Modelo clásico (quien más activa)", curvas.respuesta[i], "malo"],
    ["Uplift (S-learner)", curvas.s_learner[i], "ok"],
  ];
  const max = Math.max(...curvas.oraculo);

  return (
    <div className="tarjeta interactivo">
      <label htmlFor="presupuesto">
        El presupuesto alcanza para contactar al <strong>{pctContacto}%</strong> de 100,000 clientes
        ({entero(pctContacto * 1000)} contactos)
      </label>
      <input id="presupuesto" type="range" min={1} max={100} value={pctContacto}
        onChange={(e) => setPctContacto(Number(e.target.value))} />
      <div className="barras">
        {modelos.map(([nombre, valor, clase]) => (
          <div key={nombre} className="barra-fila">
            <span className="barra-nombre">{nombre}</span>
            <div className="barra-pista">
              <div className={`barra ${clase}`} style={{ width: `${Math.max(0, (valor / max) * 100)}%` }} />
            </div>
            <span className="barra-valor">{entero(valor)}</span>
          </div>
        ))}
      </div>
      <p className="etiqueta" style={{ marginBottom: 0 }}>
        Activaciones extra: las que no habrían ocurrido sin campaña. Calculadas con el efecto real de cada cliente.
        {curvas.respuesta[i] < curvas.aleatorio[i] && " Con este presupuesto, el modelo clásico rinde incluso menos que elegir al azar."}
      </p>
    </div>
  );
}
