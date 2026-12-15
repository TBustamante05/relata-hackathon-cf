import { useState } from 'react';
import { es } from '../i18n/es';
import { ApiError, exportarActa, type CampoExtraido, type FormatoActa } from '../services/api';

interface Props {
  jobId: string;
  campos: CampoExtraido[];
  onClose: () => void;
}

export function ExportDialog({ jobId, campos, onClose }: Props) {
  const [formato, setFormato] = useState<FormatoActa>('docx');
  const [generando, setGenerando] = useState(false);
  const [url, setUrl] = useState<string | null>(null);
  const [error, setError] = useState('');

  const sinConfirmar = campos.filter((c) => c.estado === 'propuesto').length;
  const sinEvidencia = campos.filter((c) => c.estado === 'sin_evidencia').length;
  const hayPendientes = sinConfirmar > 0 || sinEvidencia > 0;

  async function exportar(incluirSinConfirmar: boolean) {
    setGenerando(true);
    setError('');
    try {
      const r = await exportarActa(jobId, formato, incluirSinConfirmar);
      setUrl(r.url);
      window.location.assign(r.url); // la URL prefirmada fuerza la descarga (Content-Disposition)
    } catch (e) {
      setError(e instanceof ApiError ? e.message : es.errores.generico);
    } finally {
      setGenerando(false);
    }
  }

  return (
    <div className="modal-fondo" role="dialog" aria-modal="true" aria-label={es.exportar.titulo}>
      <div className="modal">
        <h2>{es.exportar.titulo}</h2>
        <fieldset>
          <legend>{es.exportar.formato}</legend>
          <label>
            <input type="radio" checked={formato === 'docx'} onChange={() => setFormato('docx')} /> {es.exportar.word}
          </label>
          <label>
            <input type="radio" checked={formato === 'pdf'} onChange={() => setFormato('pdf')} /> {es.exportar.pdf}
          </label>
        </fieldset>

        {hayPendientes && (
          <div className="advertencia">
            <p>{es.exportar.advertencia}</p>
            <ul>
              {sinConfirmar > 0 && <li>{es.exportar.sinConfirmar(sinConfirmar)}</li>}
              {sinEvidencia > 0 && <li>{es.exportar.sinEvidencia(sinEvidencia)}</li>}
            </ul>
          </div>
        )}

        {error && <p className="error">{error}</p>}
        {generando && <p>{es.exportar.generando}</p>}
        {url && (
          <p>
            <a href={url}>{es.exportar.descargar}</a>
          </p>
        )}

        <div className="acciones">
          {hayPendientes ? (
            <>
              <button className="secundario" onClick={onClose}>
                {es.exportar.volver}
              </button>
              <button onClick={() => exportar(true)} disabled={generando}>
                {es.exportar.de_todas_formas}
              </button>
            </>
          ) : (
            <>
              <button className="secundario" onClick={onClose}>
                {es.exportar.cerrar}
              </button>
              <button onClick={() => exportar(false)} disabled={generando}>
                {es.exportar.exportar}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
