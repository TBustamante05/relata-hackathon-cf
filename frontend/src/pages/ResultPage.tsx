import { useCallback, useEffect, useRef, useState } from 'react';
import { AudioPlayer, type AudioPlayerHandle } from '../components/AudioPlayer';
import { EsqueletoCampos } from '../components/Esqueleto';
import { ExportDialog } from '../components/ExportDialog';
import { FieldCard, necesitaRevision } from '../components/FieldCard';
import { IconoTick } from '../components/Icons';
import { Recorrido } from '../components/Recorrido';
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

const ETAPAS = ['SUBIDO', 'TRANSCRIBIENDO', 'EXTRAYENDO', 'LISTO'] as const;
const AVANCE: Record<string, number> = { SUBIDO: 8, TRANSCRIBIENDO: 38, TRANSCRITO: 66, EXTRAYENDO: 76, LISTO: 100 };

function mmss(seg: number) {
  return `${Math.floor(seg / 60)}:${String(seg % 60).padStart(2, '0')}`;
}

function Progreso({ estado }: { estado: string }) {
  const [seg, setSeg] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setSeg((n) => n + 1), 1000);
    return () => clearInterval(t);
  }, []);
  const clave = estado === 'TRANSCRITO' ? 'EXTRAYENDO' : estado;
  const actual = Math.max(0, ETAPAS.indexOf(clave as (typeof ETAPAS)[number]));
  const detalle = es.etapas[ETAPAS[actual]].detalle;
  return (
    <div className="progreso-caja" role="status" aria-live="polite">
      <ol className="etapas">
        {ETAPAS.map((c, i) => (
          <li key={c} className={`etapa ${i < actual ? 'hecha' : i === actual ? 'activa' : ''}`}>
            <span className="punto">{i < actual ? <IconoTick tamano={18} /> : i + 1}</span>
            {es.etapas[c].texto}
          </li>
        ))}
      </ol>
      <div className="barra-avance" aria-hidden="true">
        <div className="barra-avance-relleno" style={{ width: `${AVANCE[estado] ?? 8}%` }} />
      </div>
      <p className="progreso-detalle">{detalle}</p>
      <p className="progreso-nota">
        {es.progreso.transcurrido(mmss(seg))} · {es.progreso.tipico} {es.progreso.espera}
      </p>
    </div>
  );
}

function GuiaRevision() {
  const [visible, setVisible] = useState(() => localStorage.getItem('relata.guia') !== 'oculta');
  if (!visible) return null;
  return (
    <div className="guia">
      <div className="guia-cab">
        <strong>{es.guia.titulo}</strong>
        <button
          className="enlace"
          onClick={() => {
            localStorage.setItem('relata.guia', 'oculta');
            setVisible(false);
          }}
        >
          {es.guia.entendido}
        </button>
      </div>
      <ol>
        {es.guia.pasos.map((p, i) => (
          <li key={p.titulo}>
            <span className="rec-num">{i + 1}</span>
            <div>
              <strong>{p.titulo}</strong>
              <span>{p.texto}</span>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function ResultPage({ jobId, onNueva }: { jobId: string; onNueva: () => void }) {
  const [caso, setCaso] = useState<Caso | null>(null);
  const [plantilla, setPlantilla] = useState<Plantilla | null>(null);
  const [campos, setCampos] = useState<CampoExtraido[]>([]);
  const [aviso, setAviso] = useState('');
  const [fatal, setFatal] = useState('');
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

  async function confirmarVarios(ids: string[]) {
    setOcupado(true);
    setAviso('');
    try {
      // De a 3 en 3: respeta el límite de peticiones de la API.
      for (let i = 0; i < ids.length; i += 3) {
        const lote = await Promise.all(ids.slice(i, i + 3).map((id) => actualizarCampo(jobId, id, 'confirmar')));
        setCampos((cs) => cs.map((c) => lote.find((n) => n.campoId === c.campoId) ?? c));
      }
    } catch (e) {
      setAviso(e instanceof ApiError ? e.message : es.errores.generico);
    } finally {
      setOcupado(false);
    }
  }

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
  if (!caso)
    return (
      <section aria-busy="true">
        <div className="esqueleto" style={{ width: '40%', height: 30, marginBottom: 18 }} />
        <EsqueletoCampos n={3} />
      </section>
    );

  const sinConfirmar = campos.filter((c) => c.estado === 'propuesto').length;
  const grupos = [
    { clave: 'revisar', titulo: es.resultado.grupos.revisar, campos: campos.filter(necesitaRevision) },
    {
      clave: 'listos',
      titulo: es.resultado.grupos.listos,
      campos: campos.filter((c) => c.estado === 'propuesto' && c.confianza === 'alta'),
    },
    { clave: 'vacios', titulo: es.resultado.grupos.vacios, campos: campos.filter((c) => c.estado === 'sin_evidencia') },
    {
      clave: 'hechos',
      titulo: es.resultado.grupos.hechos,
      campos: campos.filter((c) => ['confirmado', 'editado', 'rechazado'].includes(c.estado)),
    },
  ].filter((g) => g.campos.length > 0);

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
        <>
          <Recorrido actual={1} />
          <Progreso estado={caso.estado} />
          <EsqueletoCampos n={3} />
        </>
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
          <GuiaRevision />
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
            </div>
            <button onClick={() => setExportando(true)}>{es.resultado.exportar}</button>
          </div>
          {grupos.map((g) => (
            <div className="grupo" key={g.clave}>
              <div className="grupo-cab">
                <h3>
                  {g.titulo} <span className="grupo-n">{g.campos.length}</span>
                </h3>
                {g.clave === 'listos' && (
                  <button disabled={ocupado} onClick={() => confirmarVarios(g.campos.map((c) => c.campoId))}>
                    <IconoTick tamano={16} /> {es.resultado.confirmarListos(g.campos.length)}
                  </button>
                )}
              </div>
              <div className="campos">
                {g.campos.map((c) => {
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
            </div>
          ))}
          {exportando && <ExportDialog jobId={jobId} campos={campos} onClose={() => setExportando(false)} />}
        </>
      )}
    </section>
  );
}
