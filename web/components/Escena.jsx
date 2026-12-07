"use client";

import { useVisible } from "@/lib/useVisible";

// Una "pantalla" de la historia: aparece con un fundido suave al entrar en la vista.
export default function Escena({ children, id, alta = false, centrada = false }) {
  const [ref, visible] = useVisible(0.2);
  return (
    <section id={id} ref={ref}
      className={`escena ${alta ? "alta" : ""} ${centrada ? "centrada" : ""} ${visible ? "visible" : ""}`}>
      {children}
    </section>
  );
}
