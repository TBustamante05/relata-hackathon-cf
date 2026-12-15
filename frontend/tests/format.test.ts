import { describe, expect, it } from 'vitest';
import { MAX_BYTES, mmss, nombreHablante, tipoContenido, validarArchivo } from '../src/lib/format';

describe('mmss', () => {
  it('formatea segundos como mm:ss', () => {
    expect(mmss(0)).toBe('00:00');
    expect(mmss(75.9)).toBe('01:15');
    expect(mmss(3725)).toBe('62:05');
  });
});

describe('nombreHablante', () => {
  it('convierte spk_N en Hablante N+1', () => {
    expect(nombreHablante('spk_0')).toBe('Hablante 1');
    expect(nombreHablante('spk_2')).toBe('Hablante 3');
    expect(nombreHablante(null)).toBeNull();
  });
});

describe('validarArchivo', () => {
  const audio = { name: 'entrevista.mp3', type: 'audio/mpeg', size: 1000 };
  it('acepta un audio válido', () => expect(validarArchivo(audio)).toBeNull());
  it('rechaza no-audio con mensaje en español', () => {
    expect(validarArchivo({ name: 'notas.txt', type: 'text/plain', size: 10 })).toMatch(/audio/);
  });
  it('rechaza más de 100 MB', () => {
    expect(validarArchivo({ ...audio, size: MAX_BYTES + 1 })).toMatch(/100 MB/);
  });
  it('rechaza archivos vacíos', () => expect(validarArchivo({ ...audio, size: 0 })).toMatch(/vacío/));
  it('deduce el tipo cuando el navegador lo deja vacío (.m4a)', () => {
    const m4a = { name: 'voz.m4a', type: '', size: 10 };
    expect(tipoContenido(m4a)).toBe('audio/mp4');
    expect(validarArchivo(m4a)).toBeNull();
  });
});
