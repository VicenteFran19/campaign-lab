import Link from "next/link";
import "./globals.css";

export const metadata = {
  title: "Campaign Lab",
  description: "Decide campañas bancarias con evidencia: A/B testing, inferencia causal y uplift.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="es">
      <body>
        <nav className="nav">
          <Link href="/" className="marca">Campaign Lab</Link>
          <Link href="/">Historia</Link>
          <Link href="/laboratorio">Laboratorio</Link>
          <Link href="/#arquitectura">Cómo está hecho</Link>
          <a href="https://github.com/VicenteFran19/campaign-lab">GitHub</a>
        </nav>
        <main>{children}</main>
        <footer>
          Clientes sintéticos (Banco Andino, ficticio) · Tasas reales de la SBS ·{" "}
          <a href="https://github.com/VicenteFran19/campaign-lab">Código en GitHub</a>
        </footer>
      </body>
    </html>
  );
}
