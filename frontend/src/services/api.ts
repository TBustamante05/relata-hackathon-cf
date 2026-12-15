// Cliente tipado según specs/001-audio-to-template/contracts/openapi.yaml
import { es } from '../i18n/es';
import { tipoContenido } from '../lib/format';

const BASE = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '');

export type TipoCampo = 'texto' | 'fecha' | 'numero' | 'si_no' | 'lista';
export type EstadoCaso = 'SUBIDO' | 'TRANSCRIBIENDO' | 'TRANSCRITO' | 'EXTRAYENDO' | 'LISTO' | 'ERROR';
export type EstadoCampo = 'propuesto' | 'confirmado' | 'editado' | 'rechazado' | 'sin_evidencia';
export type Confianza = 'alta' | 'media' | 'baja';

export interface CampoPlantilla {
  id: string;
  etiqueta: string;
  pregunta: string;
  tipo: TipoCampo;
  requerido?: boolean;
}
export interface Plantilla {
  id: string;
  nombre: string;
  descripcion?: string;
  campos: CampoPlantilla[];
}
export interface CampoExtraido {
  campoId: string;
  valor: string | null;
  confianza: Confianza | null;
  cita: string | null;
  timestampSegundos: number | null;
  hablante: string | null;
  estado: EstadoCampo;
  valorOriginal: string | null;
}
export interface Caso {
  jobId: string;
  estado: EstadoCaso;
  plantillaId: string;
  nombreArchivo?: string | null;
  audioUrl?: string;
  campos?: CampoExtraido[];
  error?: string | null;
  puedeReintentar?: boolean;
}
export interface UploadPost {
  url: string;
  fields: Record<string, string>;
}
export interface Pendientes {
  sinConfirmar: number;
  sinEvidencia: number;
}
export type AccionCampo = 'confirmar' | 'editar' | 'rechazar';
export type FormatoActa = 'docx' | 'pdf';

export class ApiError extends Error {
  constructor(
    public status: number,
    mensaje: string,
  ) {
    super(mensaje);
  }
}

async function pedir<T>(ruta: string, init?: RequestInit): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(`${BASE}${ruta}`, {
      ...init,
      headers: init?.body ? { 'Content-Type': 'application/json' } : undefined,
    });
  } catch {
    throw new ApiError(0, es.errores.red);
  }
  const texto = await resp.text();
  let datos: unknown = null;
  try {
    datos = texto ? JSON.parse(texto) : null;
  } catch {
    /* respuesta no JSON */
  }
  if (!resp.ok) {
    const mensaje = (datos as { mensaje?: string } | null)?.mensaje ?? es.errores.generico;
    throw new ApiError(resp.status, mensaje);
  }
  return datos as T;
}

export const listarPlantillas = () => pedir<Plantilla[]>('/plantillas');

export const crearJob = (plantillaId: string, archivo: File) =>
  pedir<{ jobId: string; upload: UploadPost }>('/jobs', {
    method: 'POST',
    body: JSON.stringify({ plantillaId, nombreArchivo: archivo.name, contentType: tipoContenido(archivo) }),
  });

/** POST multipart a S3: los campos prefirmados primero y `file` al final. */
export function subirAudio(upload: UploadPost, archivo: File, onProgreso?: (porcentaje: number) => void): Promise<void> {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    Object.entries(upload.fields).forEach(([k, v]) => form.append(k, v));
    form.append('file', archivo);
    const xhr = new XMLHttpRequest();
    xhr.open('POST', upload.url);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgreso?.(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () =>
      xhr.status >= 200 && xhr.status < 300 ? resolve() : reject(new ApiError(xhr.status, es.errores.subida));
    xhr.onerror = () => reject(new ApiError(0, es.errores.subida));
    xhr.send(form);
  });
}

export const obtenerJob = (jobId: string) => pedir<Caso>(`/jobs/${jobId}`);
export const reintentarJob = (jobId: string) =>
  pedir<{ jobId: string; estado: EstadoCaso }>(`/jobs/${jobId}/reintentar`, { method: 'POST' });
export const actualizarCampo = (jobId: string, campoId: string, accion: AccionCampo, valor?: string) =>
  pedir<CampoExtraido>(`/jobs/${jobId}/campos/${campoId}`, {
    method: 'PATCH',
    body: JSON.stringify(valor === undefined ? { accion } : { accion, valor }),
  });
export const exportarActa = (jobId: string, formato: FormatoActa, incluirSinConfirmar: boolean) =>
  pedir<{ url: string; pendientes: Pendientes }>(`/jobs/${jobId}/exportar`, {
    method: 'POST',
    body: JSON.stringify({ formato, incluirSinConfirmar }),
  });
