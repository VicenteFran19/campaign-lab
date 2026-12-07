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
          <Link href="/disenar">Diseñar</Link>
          <Link href="/medir">Medir</Link>
          <Link href="/a-quien">¿A quién?</Link>
          <Link href="/mercado">Mercado</Link>
        </nav>
        <main>{children}</main>
        <footer>
          Datos de clientes sintéticos (Banco Andino, ficticio) · Tasas reales de la SBS ·{" "}
          <a href="https://github.com/VicenteFran19/campaign-lab">Código en GitHub</a>
        </footer>
      </body>
    </html>
  );
}