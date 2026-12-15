import { useEffect, useState } from 'react';
import { es } from '../i18n/es';
import { validarArchivo } from '../lib/format';
import { ApiError, crearJob, listarPlantillas, subirAudio, type Plantilla } from '../services/api';

const DEMO_AUDIO = '/demo/entrevista-demo.mp3';
const DEMO_GUION = '/demo/guion-demo.txt';

interface Props {
  ultimoJob: string | null;
  onCreado: (jobId: string) => void;
  onContinuar: (jobId: string) => void;
}

export function UploadPage({ ultimoJob, onCreado, onContinuar }: Props) {
  const [plantillas, setPlantillas] = useState<Plantilla[] | null>(null);
  const [plantillaId, setPlantillaId] = useState('');
  const [archivo, setArchivo] = useState<File | null>(null);
  const [error, setError] = useState('');
  const [subiendo, setSubiendo] = useState(false);
  const [hayDemo, setHayDemo] = useState(false);
  const [guion, setGuion] = useState('');

  useEffect(() => {
    listarPlantillas()
      .then((p) => {
        setPlantillas(p);
        setPlantillaId(p[0]?.id ?? '');
      })
      .catch(() => setError(es.subir.errorPlantillas));
  }, []);

  // La demo existe solo si el audio se publicó (el sitio devuelve index.html para rutas inexistentes).
  useEffect(() => {
    fetch(DEMO_AUDIO, { method: 'HEAD' })
      .then((r) => setHayDemo(r.ok && (r.headers.get('content-type') ?? '').startsWith('audio/')))
      .catch(() => setHayDemo(false));
    fetch(DEMO_GUION)
      .then((r) => (r.ok && (r.headers.get('content-type') ?? '').startsWith('text/plain') ? r.text() : ''))
      .then(setGuion)
      .catch(() => setGuion(''));
  }, []);

  function elegirArchivo(f: File | null) {
    setArchivo(f);
    setError(f ? (validarArchivo(f) ?? '') : '');
  }

  async function procesar(audio: File, idPlantilla: string) {
    const problema = validarArchivo(audio);
    if (problema) return setError(problema);
    setSubiendo(true);
    setError('');
    try {
      const { jobId, upload } = await crearJob(idPlantilla, audio);
      await subirAudio(upload, audio);
      onCreado(jobId);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : es.errores.generico);
      setSubiendo(false);
    }
  }

  function enviar(e: React.FormEvent) {
    e.preventDefault();
    if (!archivo) return setError(es.subir.sinArchivo);
    void procesar(archivo, plantillaId);
  }

  async function probarDemo() {
    const plantilla = plantillas?.find((p) => p.id === 'declaracion-testigo');
    if (!plantilla) return setError(es.subir.errorPlantillas);
    try {
      const blob = await (await fetch(DEMO_AUDIO)).blob();
      await procesar(new File([blob], 'entrevista-demo.mp3', { type: 'audio/mpeg' }), plantilla.id);
    } catch {
      setError(es.subir.demoError);
    }
  }

  return (
    <section>
      <h2>{es.subir.titulo}</h2>
      <p className="subtitulo">{es.subir.subtitulo}</p>
      {ultimoJob && (
        <p>
          <button className="enlace" onClick={() => onContinuar(ultimoJob)}>
            {es.subir.continuar}
          </button>
        </p>
      )}
      {!plantillas && !error && <p>{es.subir.cargandoPlantillas}</p>}
      {plantillas && (
        <form onSubmit={enviar} className="formulario">
          <label>
            {es.subir.plantilla}
            <select value={plantillaId} onChange={(e) => setPlantillaId(e.target.value)} disabled={subiendo}>
              {plantillas.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nombre}
                </option>
              ))}
            </select>
          </label>
          <div>
            <span className="etiqueta-campo">{es.subir.archivo}</span>
            <label className={`zona-subida ${archivo ? 'con-archivo' : ''}`}>
              <span className="zona-icono" aria-hidden="true">
                {archivo ? '🎧' : '⬆️'}
              </span>
              <span className="zona-titulo">{archivo ? archivo.name : es.subir.arrastrar}</span>
              <small>{es.subir.ayuda}</small>
              <input
                type="file"
                accept="audio/*,.mp3,.wav,.m4a,.ogg,.flac"
                onChange={(e) => elegirArchivo(e.target.files?.[0] ?? null)}
                disabled={subiendo}
              />
            </label>
          </div>
          {error && <p className="error">{error}</p>}
          <button type="submit" disabled={subiendo || !archivo || !plantillaId}>
            {subiendo ? es.subir.subiendo : es.subir.iniciar}
          </button>
        </form>
      )}
      {plantillas && hayDemo && (
        <div className="demo-caja">
          <h3>{es.subir.demoTitulo}</h3>
          <p>{es.subir.demoTexto}</p>
          <audio controls preload="none" src={DEMO_AUDIO} className="reproductor" />
          <button type="button" onClick={probarDemo} disabled={subiendo}>
            {subiendo ? es.subir.demoCargando : es.subir.demoBoton}
          </button>
          {guion && (
            <details>
              <summary>{es.subir.demoGuion}</summary>
              <pre className="guion">{guion}</pre>
            </details>
          )}
        </div>
      )}
      {!plantillas && error && <p className="error">{error}</p>}
    </section>
  );
}
