import { useState } from 'react';
import { es } from '../i18n/es';
import { mmss, nombreHablante } from '../lib/format';
import type { AccionCampo, CampoExtraido, CampoPlantilla } from '../services/api';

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

export function FieldCard({ plantilla, campo, ocupado, onVerificar, onAccion }: Props) {
  const [editando, setEditando] = useState(false);
  const [borrador, setBorrador] = useState('');
  const [errorEdicion, setErrorEdicion] = useState('');

  const sinEvidencia = campo.estado === 'sin_evidencia';
  const hablante = nombreHablante(campo.hablante);
  const clases = ['campo', `campo-${campo.estado}`, necesitaRevision(campo) ? 'campo-revisar' : ''].join(' ');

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
      <header className="campo-cabecera">
        <h3>{plantilla.etiqueta}</h3>
        <span className={`chip chip-estado-${campo.estado}`}>{es.campo.estados[campo.estado]}</span>
      </header>

      {sinEvidencia ? (
        <p className="sin-evidencia">
          <strong>{es.campo.sinEvidencia}.</strong> {es.campo.sinEvidenciaAyuda}
        </p>
      ) : (
        <>
          <p className={`valor ${campo.estado === 'rechazado' ? 'tachado' : ''}`}>{campo.valor}</p>
          {campo.confianza && (
            <span className={`chip chip-confianza-${campo.confianza}`}>{es.campo.confianza[campo.confianza]}</span>
          )}
        </>
      )}

      {campo.cita && (
        <blockquote className="cita" aria-label={es.campo.cita}>
          “{campo.cita}”
          {campo.timestampSegundos !== null && (
            <footer>
              <span aria-label="segundo">{mmss(campo.timestampSegundos)}</span>
              {hablante && <span className="hablante"> · {hablante}</span>}
            </footer>
          )}
        </blockquote>
      )}

      {campo.estado === 'editado' &&
        (campo.valorOriginal ? (
          <p className="nota">
            {es.campo.original}: <em>{campo.valorOriginal}</em>
          </p>
        ) : (
          !campo.cita && <p className="nota">{es.campo.manual}</p>
        ))}

      {editando ? (
        <div className="edicion">
          <textarea value={borrador} onChange={(e) => setBorrador(e.target.value)} rows={2} autoFocus />
          {errorEdicion && <p className="error">{errorEdicion}</p>}
          <button onClick={guardar} disabled={ocupado}>
            {es.campo.guardar}
          </button>
          <button className="secundario" onClick={() => setEditando(false)}>
            {es.campo.cancelar}
          </button>
        </div>
      ) : (
        <div className="acciones">
          {campo.timestampSegundos !== null && (
            <button className="secundario" onClick={() => onVerificar(campo.timestampSegundos as number)}>
              {es.campo.verificar}
            </button>
          )}
          {!sinEvidencia && campo.estado !== 'confirmado' && campo.estado !== 'editado' && (
            <button onClick={() => onAccion('confirmar')} disabled={ocupado}>
              {es.campo.confirmar}
            </button>
          )}
          <button className="secundario" onClick={abrirEdicion} disabled={ocupado}>
            {sinEvidencia ? es.campo.ingresar : es.campo.editar}
          </button>
          {!sinEvidencia && campo.estado !== 'rechazado' && (
            <button className="peligro" onClick={() => onAccion('rechazar')} disabled={ocupado}>
              {es.campo.rechazar}
            </button>
          )}
        </div>
      )}
    </article>
  );
}
