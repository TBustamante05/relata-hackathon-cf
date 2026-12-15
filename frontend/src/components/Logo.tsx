/** Marca: icono de ondas de audio en azul + nombre en negrita (misma línea que AudioScript). */
export function Logo({ tamano = 34 }: { tamano?: number }) {
  return (
    <svg width={tamano} height={tamano} viewBox="0 0 32 32" role="img" aria-label="Relata">
      <rect width="32" height="32" rx="9" fill="#2563eb" />
      <g fill="#fff">
        <rect x="6" y="13" width="2.6" height="6" rx="1.3" />
        <rect x="10.6" y="9" width="2.6" height="14" rx="1.3" />
        <rect x="15.2" y="11.5" width="2.6" height="9" rx="1.3" />
        <rect x="19.8" y="7.5" width="2.6" height="17" rx="1.3" opacity=".6" />
        <rect x="24.4" y="12" width="2.6" height="8" rx="1.3" opacity=".6" />
      </g>
    </svg>
  );
}
