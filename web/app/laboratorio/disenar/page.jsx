import Calculadora from "@/components/Calculadora";
import experimento from "@/public/data/experimento.json";
import { tamanoMuestra } from "@/lib/estadistica";
import { entero, pct } from "@/lib/formato";

export const metadata = { title: "Diseñar el experimento · Campaign Lab" };

export default function Disenar() {
  const { peeking } = experimento;
  const base = experimento.activacion.control;
  const mitad = tamanoMuestra(base, 0.02).nTotal;
  const noventa = tamanoMuestra(base, 0.02, 0.05, 0.8, 9).nTotal;
  return (
    <>
      <h1>Diseñar el experimento</h1>
      <p className="bajada">
        Antes de lanzar una campaña: ¿cuántos clientes necesito, y qué efecto puedo llegar a ver?
      </p>
      <Calculadora />
      <div className="nota">
        <strong>El costo de un control chico.</strong> Con 50% de control bastan {entero(mitad)} clientes
        para detectar +2 puntos sobre la activación base del experimento ({pct(base)}). Con 10% de control
        se necesitan {entero(noventa)}.
        Los bancos aceptan ese costo porque cada cliente en control es una venta que no se intenta.
      </div>
      <h2>Mirar antes de tiempo engaña</h2>
      <p>
        En una simulación de 2,000 campañas <strong>sin ningún efecto</strong>, revisar el resultado
        solo al final declara "éxito" en el {pct(peeking.falsos_positivos_mirando_al_final)} de los
        casos, como promete el alpha. Revisarlo todos los días y cortar al ver p &lt; 0.05 lo hace en
        el <strong className="malo">{pct(peeking.falsos_positivos_mirando_cada_dia)}</strong>.
      </p>
    </>
  );
}
