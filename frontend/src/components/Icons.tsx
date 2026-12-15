import type { ReactNode } from 'react';

function Icono({ children, tamano = 24 }: { children: ReactNode; tamano?: number }) {
  return (
    <svg width={tamano} height={tamano} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {children}
    </svg>
  );
}
type P = { tamano?: number };
export const IconoSubir = (p: P) => (
  <Icono {...p}><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" x2="12" y1="3" y2="15" /></Icono>
);
export const IconoZap = (p: P) => (
  <Icono {...p}><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" /></Icono>
);
export const IconoArchivo = (p: P) => (
  <Icono {...p}><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z" /><polyline points="14 2 14 8 20 8" /><line x1="16" x2="8" y1="13" y2="13" /><line x1="16" x2="8" y1="17" y2="17" /></Icono>
);
export const IconoCheck = (p: P) => (
  <Icono {...p}><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" /></Icono>
);
export const IconoReloj = (p: P) => (
  <Icono {...p}><circle cx="12" cy="12" r="10" /><polyline points="12 6 12 12 16 14" /></Icono>
);
export const IconoPlay = (p: P) => (
  <Icono {...p}><polygon points="6 3 20 12 6 21 6 3" /></Icono>
);
export const IconoTick = (p: P) => (
  <Icono {...p}><polyline points="20 6 9 17 4 12" /></Icono>
);
export const IconoAudio = (p: P) => (
  <Icono {...p}><path d="M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3" /></Icono>
);
export const IconoEditar = (p: P) => (
  <Icono {...p}><path d="M12 20h9" /><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4Z" /></Icono>
);
export const IconoX = (p: P) => (
  <Icono {...p}><line x1="18" x2="6" y1="6" y2="18" /><line x1="6" x2="18" y1="6" y2="18" /></Icono>
);
export const IconoChevron = (p: P) => (
  <Icono {...p}><polyline points="6 9 12 15 18 9" /></Icono>
);
