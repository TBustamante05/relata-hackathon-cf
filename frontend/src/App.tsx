import { useEffect, useState } from 'react';
import { Logo } from './components/Logo';
import { es } from './i18n/es';
import { Landing } from './pages/Landing';
import { ResultPage } from './pages/ResultPage';
import { UploadPage } from './pages/UploadPage';

const CLAVE = 'relata:ultimoJob';
const RUTA_RESULTADO = /^#\/resultado\/([0-9a-f-]{36})$/i;

type Ruta = { vista: 'landing' } | { vista: 'nueva' } | { vista: 'resultado'; jobId: string };

function rutaActual(): Ruta {
  const h = window.location.hash;
  const r = RUTA_RESULTADO.exec(h);
  if (r) return { vista: 'resultado', jobId: r[1] };
  if (h === '#/nueva') return { vista: 'nueva' };
  return { vista: 'landing' };
}
function leerUltimo(): string | null {
  try {
    return localStorage.getItem(CLAVE);
  } catch {
    return null;
  }
}
function guardarUltimo(id: string) {
  try {
    localStorage.setItem(CLAVE, id);
  } catch {
    /* almacenamiento no disponible */
  }
}

export default function App() {
  const [ruta, setRuta] = useState<Ruta>(rutaActual());

  useEffect(() => {
    const alCambiar = () => {
      setRuta(rutaActual());
      window.scrollTo({ top: 0 });
    };
    window.addEventListener('hashchange', alCambiar);
    return () => window.removeEventListener('hashchange', alCambiar);
  }, []);

  const irNueva = () => {
    window.location.hash = '#/nueva';
  };
  const irResultado = (id: string) => {
    guardarUltimo(id);
    window.location.hash = `#/resultado/${id}`;
  };

  if (ruta.vista === 'landing') return <Landing onEmpezar={irNueva} />;

  return (
    <div className="app-fondo">
      <header className="cabecera-sitio">
        <div className="contenedor cab-int">
          <a className="marca" href="#/" aria-label={es.app.nombre}>
            <Logo /> <span>{es.app.nombre}</span>
          </a>
          <a className="enlace-nav" href="#/">
            {es.app.inicio}
          </a>
        </div>
      </header>
      <main className="app">
        {ruta.vista === 'resultado' ? (
          <ResultPage jobId={ruta.jobId} onNueva={irNueva} />
        ) : (
          <UploadPage ultimoJob={leerUltimo()} onCreado={irResultado} onContinuar={irResultado} />
        )}
      </main>
    </div>
  );
}
