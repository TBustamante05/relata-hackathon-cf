/** Marcadores de posición con brillo mientras llegan los datos. */
export function EsqueletoCampos({ n = 3 }: { n?: number }) {
  return (
    <div className="campos" aria-hidden="true">
      {Array.from({ length: n }, (_, i) => (
        <div key={i} className="esq-tarjeta">
          <div className="esqueleto" style={{ width: '38%', height: 16 }} />
          <div className="esqueleto" style={{ width: '70%', height: 26, marginTop: 14 }} />
          <div className="esqueleto" style={{ width: '90%', height: 14, marginTop: 14 }} />
        </div>
      ))}
    </div>
  );
}
