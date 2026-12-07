"use client";

import { useEffect, useRef, useState } from "react";

// Devuelve [ref, visible]: visible pasa a true la primera vez que el elemento entra en pantalla.
export function useVisible(umbral = 0.35) {
  const ref = useRef(null);
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el || visible) return;
    const obs = new IntersectionObserver(([e]) => {
      if (e.isIntersecting) { setVisible(true); obs.disconnect(); }
    }, { threshold: umbral });
    obs.observe(el);
    return () => obs.disconnect();
  }, [umbral, visible]);
  return [ref, visible];
}
