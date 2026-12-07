"use client";

import { useEffect, useState } from "react";
import { useVisible } from "@/lib/useVisible";

// Cuenta desde 0 hasta `valor` cuando aparece en pantalla.
export default function NumeroAnimado({ valor, decimales = 1, prefijo = "", sufijo = "", duracion = 1400, className = "" }) {
  const [ref, visible] = useVisible(0.5);
  const [actual, setActual] = useState(0);
  useEffect(() => {
    if (!visible) return;
    const inicio = performance.now();
    let frame;
    const paso = (t) => {
      const p = Math.min(1, (t - inicio) / duracion);
      setActual(valor * (1 - Math.pow(1 - p, 3)));  // desacelera al final
      if (p < 1) frame = requestAnimationFrame(paso);
    };
    frame = requestAnimationFrame(paso);
    return () => cancelAnimationFrame(frame);
  }, [visible, valor, duracion]);
  return <span ref={ref} className={className}>{prefijo}{actual.toFixed(decimales)}{sufijo}</span>;
}
