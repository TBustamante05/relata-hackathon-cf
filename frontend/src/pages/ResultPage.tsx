import { useCallback, useEffect, useRef, useState } from 'react';
import { AudioPlayer, type AudioPlayerHandle } from '../components/AudioPlayer';
import { ExportDialog } from '../components/ExportDialog';
import { FieldCard, necesitaRevision } from '../components/FieldCard';
import { es } from '../i18n/es';
import {
  actualizarCampo,
  ApiError,
  listarPlantillas,
  obtenerJob,
  reintentarJob,
  type AccionCampo,
  type Caso,
  type CampoExtraido,
  type Plantilla,
} from '../services/api';

const INTERVALO_MS = 3000;
const EN_CURSO = ['SUBIDO', 'TRANSCRIBIENDO', 'TRANSCRITO', 'EXTRAYENDO'];

const ETAPAS: { clave: string; texto: string }[] = [
  { clave: 'SUBIDO', texto: 'Audio recibido' },
  { clave: 'TRANSCRIBIENDO', texto: 'Transcripción' },
  { clave: 'EXTRAYENDO', texto: 'Extracción' },
  { clave: 'LISTO', texto: 'Revisión' },
];

function Etapas({ estado }: { estado: string }) {
  const actual = Math.max(0, ETAPAS.findIndex((e) => e.clave === (estado === 'TRANSCRITO' ? 'EXTRAYENDO' : estado)));
  return (
    <ol className="etapas">
      {ETAPAS.map((e, i) => (
        <li key={e.clave} className={`etapa ${i < actual ? 'hecha' : i === actual ? 'activa' : ''}`}>
          <span className="punto">{i < actual ? '✓' : i + 1}</span>
          {e.texto}
        </li>
      ))}
    </ol>
  );
}

export function ResultPage({ jobId, onNueva }: { jobId: string; onNueva: () => void }) {
  const [caso, setCaso] = useState<Caso | null>(null);
  const [plantilla, setPlantilla] = useState<Plantilla | null>(null);
  const [campos, setCampos] = useState<CampoExtraido[]>([]);
  const [aviso, setAviso] = useState('');
  const [fatal, setFatal] = useState('');
  const [soloRevisar, setSoloRevisar] = useState(false);
  const [ocupado, setOcupado] = useState(false);
  const [exportando, setExportando] = useState(false);
  const [sondeo, setSondeo] = useState(0); // incrementar reanuda el polling
  const player = useRef<AudioPlayerHandle>(null);

  // Polling hasta LISTO o ERROR; sobrevive a recargas porque el jobId está en la URL.
  useEffect(() => {
    let activo = true;
    let timer: ReturnType<typeof setTimeout>;
    async function consultar() {
      try {
        const c = await obtenerJob(jobId);
        if (!activo) return;
        setAviso('');
        setCaso(c);
        if (c.estado === 'LISTO') setCampos(c.campos ?? []);
        if (EN_CURSO.includes(c.estado)) timer = setTimeout(consultar, INTERVALO_MS);
      } catch (e) {
        if (!activo) return;
        if (e instanceof ApiError && e.status === 404) return setFatal(es.resultado.noExiste);
        setAviso(es.resultado.errorConexion);
        timer = setTimeout(consultar, INTERVALO_MS);
      }
    }
    void consultar();
    return () => {
      activo = false;
      clearTimeout(timer);
    };
  }, [jobId, sondeo]);

  useEffect(() => {
    if (!caso?.plantillaId || plantilla?.id === caso.plantillaId) return;
    listarPlantillas()
      .then((ps) => setPlantilla(ps.find((p) => p.id === caso.plantillaId) ?? null))
      .catch(() => setAviso(es.subir.errorPlantillas));
  }, [caso?.plantillaId, plantilla?.id]);

  const accion = useCallback(
    async (campoId: string, a: AccionCampo, valor?: string) => {
      setOcupado(true);
      setAviso('');
      try {
        const nuevo = await actualizarCampo(jobId, campoId, a, valor);
        setCampos((cs) => cs.map((c) => (c.campoId === campoId ? nuevo : c)));
      } catch (e) {
        setAviso(e instanceof ApiError ? e.message : es.errores.generico);
      } finally {
        setOcupado(false);
      }
    },
    [jobId],
  );

  async function reintentar() {
    try {
      await reintentarJob(jobId);
      setSondeo((n) => n + 1);
    } catch (e) {
      setAviso(e instanceof ApiError ? e.message : es.errores.generico);
    }
  }

  if (fatal)
    return (
      <section>
        <p className="error">{fatal}</p>
        <button onClick={onNueva}>{es.resultado.nueva}</button>
      </section>
    );
  if (!caso) return <p>{es.estados.SUBIDO}</p>;

  const sinConfirmar = campos.filter((c) => c.estado === 'propuesto').length;
  const visibles = soloRevisar ? campos.filter(necesitaRevision) : campos;

  return (
    <section>
      <div className="barra">
        <h2>
          {es.resultado.titulo}
          {plantilla ? ` · ${plantilla.nombre}` : ''}
        </h2>
        <button className="secundario" onClick={onNueva}>
          {es.resultado.nueva}
        </button>
      </div>
      {caso.nombreArchivo && <p className="nota">{caso.nombreArchivo}</p>}
      {aviso && <p className="error">{aviso}</p>}

      {EN_CURSO.includes(caso.estado) && (
        <div className="progreso-caja" role="status">
          <Etapas estado={caso.estado} />
          <p>{es.estados[caso.estado]}</p>
        </div>
      )}

      {caso.estado === 'ERROR' && (
        <div className="error-caja" role="alert">
          <p>{caso.error ?? es.errores.generico}</p>
          {caso.puedeReintentar ? (
            <button onClick={reintentar}>{es.resultado.reintentar}</button>
          ) : (
            <button onClick={onNueva}>{es.resultado.nueva}</button>
          )}
        </div>
      )}

      {caso.estado === 'LISTO' && plantilla && (
        <>
          {caso.audioUrl && (
            <div className="reproductor-fijo">
              <AudioPlayer ref={player} src={caso.audioUrl} />
            </div>
          )}
          <div className="barra">
            <div className="resumen">
              <span className={`pildora ${sinConfirmar > 0 ? 'pildora-aviso' : 'pildora-ok'}`}>
                {sinConfirmar > 0 ? es.resultado.pendientes(sinConfirmar) : es.resultado.todoRevisado}
              </span>
              <label className="interruptor">
                <input type="checkbox" checked={soloRevisar} onChange={(e) => setSoloRevisar(e.target.checked)} />
                {es.resultado.filtroRevisar}
              </label>
            </div>
            <button onClick={() => setExportando(true)}>{es.resultado.exportar}</button>
          </div>
          {visibles.length === 0 && <p>{es.resultado.sinCamposRevisar}</p>}
          <div className="campos">
            {visibles.map((c) => {
              const def = plantilla.campos.find((p) => p.id === c.campoId);
              if (!def) return null;
              return (
                <FieldCard
                  key={c.campoId}
                  plantilla={def}
                  campo={c}
                  ocupado={ocupado}
                  onVerificar={(s) => player.current?.saltar(s)}
                  onAccion={(a, v) => accion(c.campoId, a, v)}
                />
              );
            })}
          </div>
          {exportando && <ExportDialog jobId={jobId} campos={campos} onClose={() => setExportando(false)} />}
        </>
      )}
    </section>
  );
}
