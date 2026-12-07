"use client";

import { useEffect, useState } from "react";
import { useVisible } from "@/lib/useVisible";

// Muestra el número del reporte y, un momento después, cómo se "desinfla" hasta el efecto real.
export default function Encoger({ desde, hasta, sufijo = " pts" }) {
  const [ref, visible] = useVisible(0.6);
  const [valor, setValor] = useState(desde);
  const [listo, setListo] = useState(false);
  useEffect(() => {
    if (!visible) return;
    const espera = setTimeout(() => {
      const inicio = performance.now();
      const paso = (t) => {
        const p = Math.min(1, (t - inicio) / 1600);
        setValor(desde + (hasta - desde) * (1 - Math.pow(1 - p, 3)));
        if (p < 1) requestAnimationFrame(paso); else setListo(true);
      };
      requestAnimationFrame(paso);
    }, 900);
    return () => clearTimeout(espera);
  }, [visible, desde, hasta]);
  return (
    <div ref={ref} className="encoger">
      <span className={`gigante ${listo ? "ok" : "malo"}`}>+{valor.toFixed(1)}{sufijo}</span>
      <span className={`tachado ${listo ? "mostrar" : ""}`}>el reporte decía +{desde.toFixed(1)}{sufijo}</span>
    </div>
  );
}
