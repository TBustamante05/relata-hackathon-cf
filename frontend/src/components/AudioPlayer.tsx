import { forwardRef, useImperativeHandle, useRef } from 'react';

export interface AudioPlayerHandle {
  /** Salta al segundo indicado y reproduce. */
  saltar: (segundos: number) => void;
}

export const AudioPlayer = forwardRef<AudioPlayerHandle, { src: string }>(function AudioPlayer({ src }, ref) {
  const audio = useRef<HTMLAudioElement>(null);
  useImperativeHandle(ref, () => ({
    saltar(segundos) {
      const el = audio.current;
      if (!el) return;
      el.currentTime = segundos;
      void el.play().catch(() => undefined); // el navegador puede bloquear la reproducción automática
    },
  }));
  return <audio ref={audio} src={src} controls preload="metadata" className="reproductor" />;
});
