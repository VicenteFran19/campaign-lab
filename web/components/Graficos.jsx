"use client";

import {
  CartesianGrid, ErrorBar, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Scatter,
  ScatterChart, Tooltip, XAxis, YAxis, Bar, BarChart, Cell,
} from "recharts";

const COLORES = { acento: "#0f766e", gris: "#a8a29e", alerta: "#b45309", malo: "#b91c1c", texto: "#1c1917" };

// Escenario B: transacciones promedio por mes, piloto vs resto
export function GraficoRegiones({ datos, mesInicio = 9 }) {
  const porMes = {};
  for (const d of datos) {
    const fila = (porMes[d.mes] ??= { mes: d.mes, piloto: [0, 0], resto: [0, 0] });
    const g = d.region_piloto ? fila.piloto : fila.resto;
    g[0] += d.transacciones_promedio * d.clientes;
    g[1] += d.clientes;
  }
  const serie = Object.values(porMes).map((f) => ({
    mes: f.mes,
    "Norte y Sur (piloto)": +(f.piloto[0] / f.piloto[1]).toFixed(2),
    "Resto": +(f.resto[0] / f.resto[1]).toFixed(2),
  }));
  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={serie} margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
        <CartesianGrid stroke="#e7e5e4" />
        <XAxis dataKey="mes" label={{ value: "mes", position: "insideBottomRight", offset: -5 }} />
        <YAxis domain={["auto", "auto"]} />
        <Tooltip />
        <Legend />
        <ReferenceLine x={mesInicio} stroke={COLORES.alerta} strokeDasharray="4 4" label="campaña" />
        <Line type="linear" dataKey="Norte y Sur (piloto)" stroke={COLORES.acento} strokeWidth={2} dot={false} />
        <Line type="linear" dataKey="Resto" stroke={COLORES.gris} strokeWidth={2} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

// Event study: efecto por mes con intervalo de confianza
export function GraficoEventStudy({ datos }) {
  const serie = datos.map((d) => ({ mes: d.mes, efecto: d.efecto, error: [d.efecto - d.ic_inf, d.ic_sup - d.efecto] }));
  return (
    <ResponsiveContainer width="100%" height={280}>
      <ScatterChart margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
        <CartesianGrid stroke="#e7e5e4" />
        <XAxis dataKey="mes" type="number" domain={[0.5, 12.5]} ticks={[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]} />
        <YAxis dataKey="efecto" type="number" />
        <Tooltip formatter={(v) => (typeof v === "number" ? v.toFixed(3) : v)} />
        <ReferenceLine y={0} stroke={COLORES.texto} />
        <ReferenceLine x={8.5} stroke={COLORES.alerta} strokeDasharray="4 4" label="campaña" />
        <Scatter data={serie} fill={COLORES.acento}>
          <ErrorBar dataKey="error" width={4} stroke={COLORES.acento} direction="y" />
        </Scatter>
      </ScatterChart>
    </ResponsiveContainer>
  );
}

// Curva Qini: activaciones incrementales acumuladas según a qué % se envía
export function GraficoQini({ curvas }) {
  const nombres = { respuesta: "Modelo de respuesta", s_learner: "S-learner", t_learner: "T-learner", x_learner: "X-learner" };
  const colores = { respuesta: COLORES.malo, s_learner: COLORES.acento, t_learner: "#6366f1", x_learner: "#a855f7" };
  const base = curvas.respuesta;
  const total = base[base.length - 1].incremental;
  const serie = base.map((p, i) => {
    const fila = { fraccion: Math.round(p.fraccion * 100), "Al azar": +(p.fraccion * total).toFixed(1) };
    for (const m of Object.keys(nombres)) fila[nombres[m]] = +curvas[m][i].incremental.toFixed(1);
    return fila;
  });
  return (
    <ResponsiveContainer width="100%" height={320}>
      <LineChart data={serie} margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
        <CartesianGrid stroke="#e7e5e4" />
        <XAxis dataKey="fraccion" unit="%" label={{ value: "% de clientes contactados", position: "insideBottomRight", offset: -5 }} />
        <YAxis />
        <Tooltip />
        <Legend />
        <Line dataKey="Al azar" stroke={COLORES.gris} strokeDasharray="5 5" dot={false} />
        {Object.entries(nombres).map(([m, n]) => (
          <Line key={m} dataKey={n} stroke={colores[m]} strokeWidth={m === "s_learner" ? 3 : 1.5} dot={false} />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

// Mercado: tasa de tarjetas por banco frente al promedio del sistema
export function GraficoMercado({ datos, promedio }) {
  return (
    <ResponsiveContainer width="100%" height={Math.max(260, datos.length * 34)}>
      <BarChart data={datos} layout="vertical" margin={{ top: 25, right: 30, bottom: 10, left: 40 }}>
        <CartesianGrid stroke="#e7e5e4" horizontal={false} />
        <XAxis type="number" unit="%" />
        <YAxis type="category" dataKey="banco" width={140} interval={0} />
        <Tooltip formatter={(v) => `${v}%`} />
        <ReferenceLine x={promedio} stroke={COLORES.texto} strokeDasharray="4 4" label={{ value: "promedio", position: "top" }} />
        <Bar dataKey="tasa_anual_pct" name="Tasa anual">
          {datos.map((d) => (
            <Cell key={d.banco} fill={d.tasa_anual_pct <= promedio ? COLORES.acento : COLORES.alerta} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
