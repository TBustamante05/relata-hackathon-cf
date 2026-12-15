import { useState } from 'react';
import { es } from '../i18n/es';
import { mmss, nombreHablante } from '../lib/format';
import type { AccionCampo, CampoExtraido, CampoPlantilla } from '../services/api';
import { IconoChevron, IconoEditar, IconoPlay, IconoTick, IconoX } from './Icons';

interface Props {
  plantilla: CampoPlantilla;
  campo: CampoExtraido;
  ocupado: boolean;
  onVerificar: (segundos: number) => void;
  onAccion: (accion: AccionCampo, valor?: string) => void;
}

export function necesitaRevision(c: CampoExtraido): boolean {
  return c.estado === 'propuesto' && c.confianza !== 'alta';
}

/** Fila compacta: valor, confianza y acciones en una línea; la cita se despliega solo si hace falta. */
export function FieldCard({ plantilla, campo, ocupado, onVerificar, onAccion }: Props) {
  const [abierto, setAbierto] = useState(() => necesitaRevision(campo));
  const [editando, setEditando] = useState(false);
  const [borrador, setBorrador] = useState('');
  const [errorEdicion, setErrorEdicion] = useState('');

  const sinEvidencia = campo.estado === 'sin_evidencia';
  const hablante = nombreHablante(campo.hablante);
  const hecho = campo.estado === 'confirmado' || campo.estado === 'editado';
  const clases = ['fila', `fila-${campo.estado}`, necesitaRevision(campo) ? 'fila-revisar' : ''].join(' ');

  function abrirEdicion() {
    setBorrador(campo.valor ?? '');
    setErrorEdicion('');
    setEditando(true);
  }
  function guardar() {
    if (!borrador.trim()) {
      setErrorEdicion(es.campo.valorVacio);
      return;
    }
    onAccion('editar', borrador.trim());
    setEditando(false);
  }

  return (
    <article className={clases}>
      <div className="fila-principal">
        <div className="fila-texto">
          <span className="fila-etiqueta">{plantilla.etiqueta}</span>
          {editando ? (
            <div className="fila-edicion">
              <input
                value={borrador}
                autoFocus
                aria-label={plantilla.etiqueta}
                onChange={(e) => setBorrador(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') guardar();
                  if (e.key === 'Escape') setEditando(false);
                }}
              />
              <button onClick={guardar} disabled={ocupado}>
                {es.campo.guardar}
              </button>
              <button className="secundario" onClick={() => setEditando(false)}>
                {es.campo.cancelar}
              </button>
              {errorEdicion && <span className="error">{errorEdicion}</span>}
            </div>
          ) : sinEvidencia ? (
            <span className="fila-vacio">{es.campo.sinEvidencia}</span>
          ) : (
            <span className={`fila-valor ${campo.estado === 'rechazado' ? 'tachado' : ''}`}>{campo.valor}</span>
          )}
        </div>

        {!editando && (
          <>
            {campo.confianza && !hecho && campo.estado !== 'rechazado' && (
              <span className={`chip chip-confianza-${campo.confianza}`}>{es.campo.confianza[campo.confianza]}</span>
            )}
            {(hecho || campo.estado === 'rechazado') && (
              <span className={`chip chip-estado-${campo.estado}`}>{es.campo.estados[campo.estado]}</span>
            )}
            <div className="fila-acciones">
              {!sinEvidencia && !hecho && (
                <button
                  className="icono icono-ok"
                  onClick={() => onAccion('confirmar')}
                  disabled={ocupado}
                  title={es.campo.confirmar}
                  aria-label={`${es.campo.confirmar}: ${plantilla.etiqueta}`}
                >
                  <IconoTick tamano={18} />
                </button>
              )}
              <button
                className="icono"
                onClick={abrirEdicion}
                disabled={ocupado}
                title={sinEvidencia ? es.campo.ingresar : es.campo.editar}
                aria-label={`${sinEvidencia ? es.campo.ingresar : es.campo.editar}: ${plantilla.etiqueta}`}
              >
                <IconoEditar tamano={17} />
              </button>
              {!sinEvidencia && campo.estado !== 'rechazado' && (
                <button
                  className="icono icono-mal"
                  onClick={() => onAccion('rechazar')}
                  disabled={ocupado}
                  title={es.campo.rechazar}
                  aria-label={`${es.campo.rechazar}: ${plantilla.etiqueta}`}
                >
                  <IconoX tamano={18} />
                </button>
              )}
              {campo.cita && (
                <button
                  className={`icono ${abierto ? 'icono-abierto' : ''}`}
                  onClick={() => setAbierto((a) => !a)}
                  aria-expanded={abierto}
                  title={es.campo.cita}
                  aria-label={`${es.campo.cita}: ${plantilla.etiqueta}`}
                >
                  <IconoChevron tamano={18} />
                </button>
              )}
            </div>
          </>
        )}
      </div>

      {abierto && campo.cita && !editando && (
        <div className="fila-detalle">
          <blockquote className="fila-cita">“{campo.cita}”</blockquote>
          <div className="fila-meta">
            {campo.timestampSegundos !== null && (
              <button className="secundario pequeno" onClick={() => onVerificar(campo.timestampSegundos as number)}>
                <IconoPlay tamano={13} /> {es.campo.verificar} · {mmss(campo.timestampSegundos)}
              </button>
            )}
            {hablante && <span className="nota">{hablante}</span>}
            {campo.estado === 'editado' && campo.valorOriginal && (
              <span className="nota">
                {es.campo.original}: <em>{campo.valorOriginal}</em>
              </span>
            )}
          </div>
        </div>
      )}
      {sinEvidencia && !editando && <p className="fila-ayuda">{es.campo.sinEvidenciaAyuda}</p>}
    </article>
  );
}
