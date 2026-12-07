import Calculadora from "@/components/Calculadora";
import PasoLab from "@/components/PasoLab";
import SimuladorPeeking from "@/components/SimuladorPeeking";
import experimento from "@/public/data/experimento.json";
import { efectoMinimoDetectable, tamanoMuestra } from "@/lib/estadistica";
import { entero, pct } from "@/lib/formato";

export const metadata = { title: "Paso 1: Diseña · Campaign Lab" };

export default function Disenar() {
  const base = experimento.activacion.control;
  const mitad = tamanoMuestra(base, 0.02).nTotal;
  const noventa = tamanoMuestra(base, 0.02, 0.05, 0.8, 9).nTotal;
  const mde = efectoMinimoDetectable(base, 10_000, 90_000);
  return (
    <PasoLab paso="disenar" titulo="Diseña antes de lanzar"
      porque="Antes de enviar una sola oferta hay que saber si el experimento podrá ver algo. Un experimento chico no detecta un efecto real y uno mal mirado celebra efectos que no existen."
      aprendiste={<>Con 100 mil clientes y 10% de control puedes detectar efectos desde <strong>{(mde * 100).toFixed(2)} puntos</strong>. Y la duración se fija antes de empezar: mirar todos los días infla los falsos éxitos. Ya lanzaste la campaña; ahora toca medirla.</>}>
      <h2>Calculadora de tamaño de muestra</h2>
      <Calculadora />
      <div className="nota">
        <strong>El costo de un control chico.</strong> Con 50% de control bastan {entero(mitad)} clientes
        para detectar +2 puntos sobre la activación base ({pct(base)}). Con 10% de control se necesitan{" "}
        {entero(noventa)}. Los bancos aceptan ese costo porque cada cliente en control es una venta que
        no se intenta.
      </div>
      <h2>Fija la duración y no mires antes</h2>
      <SimuladorPeeking />
    </PasoLab>
  );
}
