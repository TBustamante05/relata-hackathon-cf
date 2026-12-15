import { useEffect, useState } from 'react';
import { IconoAudio, IconoSubir } from '../components/Icons';
import { Recorrido } from '../components/Recorrido';
import { es } from '../i18n/es';
import { validarArchivo } from '../lib/format';
import { ApiError, crearJob, listarPlantillas, subirAudio, type Plantilla } from '../services/api';

const DEMO_AUDIO = '/demo/entrevista-demo.mp3';
const DEMO_GUION = '/demo/guion-demo.txt';

interface Props {
  onCreado: (jobId: string) => void;
}

export function UploadPage({ onCreado }: Props) {
  const [plantillas, setPlantillas] = useState<Plantilla[] | null>(null);
  const [plantillaId, setPlantillaId] = useState('');
  const [archivo, setArchivo] = useState<File | null>(null);
  const [error, setError] = useState('');
  const [subiendo, setSubiendo] = useState(false);
  const [pct, setPct] = useState(0);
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
    setPct(0);
    setError('');
    try {
      const { jobId, upload } = await crearJob(idPlantilla, audio);
      await subirAudio(upload, audio, setPct);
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

  const plantilla = plantillas?.find((p) => p.id === plantillaId);
  const barra = subiendo ? (
    <div className="subida-barra" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
      <div className="subida-relleno" style={{ width: `${Math.max(pct, 4)}%` }} />
      <span>{es.subir.subiendoPct(pct)}</span>
    </div>
  ) : null;

  return (
    <section>
      <h2>{es.subir.titulo}</h2>
      <p className="subtitulo">{es.subir.subtitulo}</p>
      <Recorrido actual={0} />
      {!plantillas && !error && (
        <div className="esq-tarjeta" aria-busy="true" aria-label={es.subir.cargandoPlantillas}>
          <div className="esqueleto" style={{ width: '30%', height: 16 }} />
          <div className="esqueleto" style={{ width: '100%', height: 44, marginTop: 12 }} />
          <div className="esqueleto" style={{ width: '100%', height: 150, marginTop: 22 }} />
        </div>
      )}
      {plantillas && (
        <form onSubmit={enviar} className="formulario">
          <label>
            <span className="etiqueta-campo">{es.subir.paso1}</span>
            <select value={plantillaId} onChange={(e) => setPlantillaId(e.target.value)} disabled={subiendo}>
              {plantillas.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nombre}
                </option>
              ))}
            </select>
            {plantilla && (
              <small className="plantilla-info">
                {plantilla.descripcion ? `${plantilla.descripcion} · ` : ''}
                {es.subir.campos(plantilla.campos.length)}
              </small>
            )}
          </label>
          <div>
            <span className="etiqueta-campo">{es.subir.paso2}</span>
            <label className={`zona-subida ${archivo ? 'con-archivo' : ''}`}>
              <span className="zona-icono" aria-hidden="true">
                {archivo ? <IconoAudio tamano={28} /> : <IconoSubir tamano={28} />}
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
          {!hayDemo && barra}
          <button type="submit" disabled={subiendo || !archivo || !plantillaId}>
            {subiendo ? es.subir.subiendoPct(pct) : es.subir.iniciar}
          </button>
        </form>
      )}
      {plantillas && hayDemo && (
        <details className="demo-caja">
          <summary>
            <span>
              <strong>{es.subir.demoTitulo}</strong>
              <small>{es.subir.demoResumen}</small>
            </span>
          </summary>
          <div className="demo-cuerpo">
            <p>{es.subir.demoTexto}</p>
            <audio controls preload="none" src={DEMO_AUDIO} className="reproductor" />
            <button type="button" onClick={probarDemo} disabled={subiendo}>
              {subiendo ? es.subir.demoCargando : es.subir.demoBoton}
            </button>
            {subiendo && barra}
            {guion && (
              <details>
                <summary>{es.subir.demoGuion}</summary>
                <pre className="guion">{guion}</pre>
              </details>
            )}
          </div>
        </details>
      )}
      {!plantillas && error && <p className="error">{error}</p>}
    </section>
  );
}
