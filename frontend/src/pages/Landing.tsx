import { IconoArchivo, IconoCheck, IconoPlay, IconoReloj, IconoSubir, IconoZap } from '../components/Icons';
import { Logo } from '../components/Logo';
import { es } from '../i18n/es';

const L = es.landing;
const ICONOS = [
  { Icono: IconoSubir, clase: 'ico-azul' },
  { Icono: IconoArchivo, clase: 'ico-verde' },
  { Icono: IconoZap, clase: 'ico-morado' },
];

function ir(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function Onda({ barras = 8 }: { barras?: number }) {
  return (
    <div className="onda" aria-hidden="true">
      {Array.from({ length: barras }).map((_, i) => (
        <span key={i} style={{ animationDelay: `${i * 0.12}s` }} />
      ))}
    </div>
  );
}

export function Landing({ onEmpezar }: { onEmpezar: () => void }) {
  return (
    <div className="landing">
      <header className="cabecera-sitio">
        <div className="contenedor cab-int">
          <a className="marca" href="#/" aria-label={es.app.nombre}>
            <Logo /> <span>{es.app.nombre}</span>
          </a>
          <nav className="nav-links">
            <button className="enlace-nav" onClick={() => ir('como-funciona')}>
              {L.navComo}
            </button>
            <button className="enlace-nav" onClick={() => ir('beneficios')}>
              {L.navPor}
            </button>
            <button className="btn" onClick={onEmpezar}>
              {L.cta}
            </button>
          </nav>
        </div>
      </header>

      <section className="hero">
        <div className="contenedor hero-int">
          <h1>
            {L.heroA}
            <span className="azul">{L.heroB}</span>
          </h1>
          <p className="hero-texto">{L.heroTexto}</p>
          <div className="hero-botones">
            <button className="btn btn-lg" onClick={onEmpezar}>
              <IconoSubir tamano={20} /> {L.heroCta}
            </button>
            <button className="btn btn-borde btn-lg" onClick={() => ir('como-funciona')}>
              {L.heroCta2}
            </button>
          </div>
          <p className="hero-nota">{L.heroNota}</p>

          <div className="vista-previa" aria-hidden="true">
            <Onda barras={28} />
            <div className="vp-campo">
              <div className="vp-cab">
                <span>{L.ejemploEtiqueta}</span>
                <span className="chip chip-confianza-alta">{L.ejemploConfianza}</span>
              </div>
              <p className="vp-valor">{L.ejemploValor}</p>
              <blockquote className="cita">
                “{L.ejemploCita}”
                <footer>
                  <span>00:23</span> · {L.ejemploHablante}
                </footer>
              </blockquote>
              <span className="vp-boton">
                <IconoPlay tamano={14} /> {L.ejemploVerificar}
              </span>
            </div>
          </div>
        </div>
      </section>

      <section id="como-funciona" className="seccion seccion-gris">
        <div className="contenedor">
          <h2 className="titulo-seccion">{L.pasosTitulo}</h2>
          <div className="tarjetas-3">
            {L.pasos.map((p, i) => {
              const { Icono, clase } = ICONOS[i];
              return (
                <article className="tarjeta tarjeta-paso" key={p.t}>
                  <div className={`icono-caja ${clase}`}>
                    <Icono />
                  </div>
                  <h3>{p.t}</h3>
                  <p>{p.d}</p>
                </article>
              );
            })}
          </div>
        </div>
      </section>

      <section id="beneficios" className="seccion">
        <div className="contenedor beneficios">
          <div>
            <h2>{L.beneficiosTitulo}</h2>
            <ul className="lista-checks">
              {L.beneficios.map((b) => (
                <li key={b}>
                  <span className="check">
                    <IconoCheck tamano={20} />
                  </span>
                  {b}
                </li>
              ))}
            </ul>
          </div>
          <div className="caja-tiempo">
            <span className="reloj">
              <IconoReloj tamano={48} />
            </span>
            <div className="tiempo-valor">{L.tiempoValor}</div>
            <div className="tiempo-texto">{L.tiempoTexto}</div>
            <Onda barras={8} />
            <div className="tiempo-antes">{L.tiempoAntes}</div>
          </div>
        </div>
      </section>

      <section className="cierre">
        <div className="contenedor cierre-int">
          <h2>{L.cierreTitulo}</h2>
          <p>{L.cierreTexto}</p>
          <button className="btn btn-blanco btn-lg" onClick={onEmpezar}>
            {L.heroCta}
          </button>
        </div>
      </section>

      <footer className="pie">
        <div className="marca marca-pie">
          <Logo tamano={26} /> <span>{es.app.nombre}</span>
        </div>
        <p>{L.pie}</p>
      </footer>
    </div>
  );
}
