import { es } from '../i18n/es';
import { IconoTick } from './Icons';

/** Stepper de 3 pasos: explica, a primera vista, qué hace Relata y cómo se usa. */
export function Recorrido({ actual }: { actual: 0 | 1 | 2 }) {
  return (
    <ol className="stepper" aria-label="Cómo funciona">
      {es.recorrido.map((p, i) => (
        <li key={p.titulo} className={i < actual ? 'hecho' : i === actual ? 'actual' : ''}>
          <span className="st-punto">{i < actual ? <IconoTick tamano={24} /> : i + 1}</span>
          <strong>{p.titulo}</strong>
          <span className="st-texto">{p.texto}</span>
        </li>
      ))}
    </ol>
  );
}
