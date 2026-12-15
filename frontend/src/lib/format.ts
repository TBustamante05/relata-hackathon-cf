import { es } from '../i18n/es';

export const MAX_BYTES = 100 * 1024 * 1024;
const EXTENSIONES: Record<string, string> = {
  mp3: 'audio/mpeg',
  wav: 'audio/wav',
  m4a: 'audio/mp4',
  mp4: 'audio/mp4',
  ogg: 'audio/ogg',
  flac: 'audio/flac',
  webm: 'audio/webm',
  amr: 'audio/amr',
};

export function extension(nombre: string): string {
  const i = nombre.lastIndexOf('.');
  return i < 0 ? '' : nombre.slice(i + 1).toLowerCase();
}

/** Tipo MIME del archivo; algunos navegadores lo dejan vacío (p. ej. .m4a). */
export function tipoContenido(f: { name: string; type: string }): string {
  if (f.type.toLowerCase().startsWith('audio/')) return f.type;
  return EXTENSIONES[extension(f.name)] ?? f.type;
}

/** Devuelve un mensaje en español si el archivo no es válido, o null. */
export function validarArchivo(f: { name: string; type: string; size: number }): string | null {
  if (!(extension(f.name) in EXTENSIONES) || !tipoContenido(f).toLowerCase().startsWith('audio/')) {
    return es.archivo.tipo;
  }
  if (f.size <= 0) return es.archivo.vacio;
  if (f.size > MAX_BYTES) return es.archivo.tamano;
  return null;
}

export function mmss(segundos: number): string {
  const s = Math.max(0, Math.floor(segundos));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

/** `spk_0` → `Hablante 1`. */
export function nombreHablante(etiqueta: string | null | undefined): string | null {
  if (!etiqueta) return null;
  const m = /^spk_(\d+)$/.exec(etiqueta);
  return m ? `Hablante ${Number(m[1]) + 1}` : etiqueta;
}
