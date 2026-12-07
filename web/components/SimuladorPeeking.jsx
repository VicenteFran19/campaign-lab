"use client";

import { useState } from "react";
import { normPpf } from "@/lib/estadistica";
import { pct } from "@/lib/formato";

// Generador pseudoaleatorio con semilla (mulberry32): mismos resultados en cada visita
function rng(semilla) {
  let a = semilla >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Conversiones de n clientes con probabilidad p (aproximación normal a la binomial)
function binomial(azar, n, p) {
  const u1 = Math.max(azar(), 1e-12);
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * azar());
  return Math.max(0, Math.round(n * p + z * Math.sqrt(n * p * (1 - p))));
}

// Corre campañas SIN efecto real y cuenta cuántas se declaran "exitosas"
function simular(dias, cadaCuantos, campañas = 1000, clientesDia = 500, p = 0.18) {
  const azar = rng(7);
  const zCrit = normPpf(0.975);
  const n = clientesDia / 2;
  let alFinal = 0;
  let mirando = 0;
  for (let e = 0; e < campañas; e++) {
    let cC = 0, cT = 0, exito = false, ultimo = false;
    for (let d = 1; d <= dias; d++) {
      cC += binomial(azar, n, p);
      cT += binomial(azar, n, p);
      const nAc = n * d;
      const pool = (cC + cT) / (2 * nAc);
      const z = Math.abs(cT / nAc - cC / nAc) / Math.sqrt(pool * (1 - pool) * (2 / nAc));
      const sig = z > zCrit;
      if (sig && (d % cadaCuantos === 0 || d === dias)) exito = true;
      if (d === dias) ultimo = sig;
    }
    if (ultimo) alFinal++;
    if (exito) mirando++;
  }
  return { alFinal: alFinal / campañas, mirando: mirando / campañas };
}

export default function SimuladorPeeking() {
  const [dias, setDias] = useState(30);
  const [cada, setCada] = useState(1);
  const [res, setRes] = useState(null);

  return (
    <div className="tarjeta interactivo">
      <p style={{ marginTop: 0 }}>
        Simulemos <strong>1,000 campañas que no sirven para nada</strong>: el grupo con campaña y el de
        control activan exactamente igual. Cualquier "éxito" es un falso positivo.
      </p>
      <div className="grilla" style={{ gridTemplateColumns: "1fr 1fr" }}>
        <div>
          <label>Duración de la campaña: {dias} días</label>
          <input type="range" min={7} max={60} value={dias} onChange={(e) => { setDias(Number(e.target.value)); setRes(null); }} />
        </div>
        <div>
          <label>El gerente revisa cada {cada} día(s)</label>
          <input type="range" min={1} max={15} value={cada} onChange={(e) => { setCada(Number(e.target.value)); setRes(null); }} />
        </div>
      </div>
      <button className="boton" onClick={() => setRes(simular(dias, cada))}>Simular 1,000 campañas</button>
      {res && (
        <div className="grilla" style={{ marginTop: "1rem" }}>
          <div>
            <div className="etiqueta">Revisando solo al final</div>
            <div className="cifra ok">{pct(res.alFinal)}</div>
            <div className="etiqueta">de falsos éxitos (lo esperado: 5%)</div>
          </div>
          <div>
            <div className="etiqueta">Cortando apenas "sale significativo"</div>
            <div className="cifra malo">{pct(res.mirando)}</div>
            <div className="etiqueta">de falsos éxitos</div>
          </div>
        </div>
      )}
    </div>
  );
}
