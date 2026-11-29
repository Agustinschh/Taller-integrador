import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronDown, Home } from 'lucide-react';
import API_BASE_URL from '../../config';

/*
 * Menu principal de la tienda:
 * Inicio | Productos | Categorias | Por edad | Por pelicula | Ofertas | Combos
 * Las opciones de los desplegables salen de la base de datos y llevan al
 * catalogo (/productos) con el filtro aplicado.
 */

const useOpcionesMenu = () => {
  const [grupos, setGrupos] = useState({ categorias: [], edades: [], peliculas: [] });

  useEffect(() => {
    const cargar = async (url) => {
      try {
        const r = await fetch(`${API_BASE_URL}/${url}`);
        return r.ok ? await r.json() : [];
      } catch {
        return [];
      }
    };
    Promise.all([cargar('categorias/?con_productos=true'), cargar('edades/'), cargar('peliculas/')])
      .then(([categorias, edades, peliculas]) => setGrupos({ categorias, edades, peliculas }));
  }, []);

  return [
    {
      titulo: 'Categorías',
      opciones: grupos.categorias.map((c) => ({ label: c.nombre, path: `/productos?categoria=${encodeURIComponent(c.nombre)}` })),
    },
    {
      titulo: 'Por edad',
      opciones: grupos.edades.map((e) => ({ label: e.rango, path: `/productos?edad=${encodeURIComponent(e.rango)}` })),
    },
    {
      titulo: 'Por película',
      opciones: grupos.peliculas.map((p) => ({ label: p.nombre, path: `/productos?pelicula=${encodeURIComponent(p.nombre)}` })),
    },
  ];
};

const LINKS_SIMPLES_ANTES = [
  { label: 'Productos', path: '/productos' },
];
const LINKS_SIMPLES_DESPUES = [
  { label: 'Ofertas', path: '/TodasOfertas' },
  { label: 'Combos', path: '/combos' },
];

const claseItem = 'px-3 py-2 rounded-md text-sm xl:text-base font-medium text-black hover:bg-[#283655] hover:text-white transition-colors whitespace-nowrap';

export function MenuEscritorio() {
  const navigate = useNavigate();
  const grupos = useOpcionesMenu();
  const [abierto, setAbierto] = useState(null);
  const menuRef = useRef(null);

  // Cerrar el desplegable al hacer clic afuera
  useEffect(() => {
    const cerrar = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) setAbierto(null);
    };
    document.addEventListener('mousedown', cerrar);
    return () => document.removeEventListener('mousedown', cerrar);
  }, []);

  const ir = (path) => {
    setAbierto(null);
    navigate(path);
  };

  return (
    <nav className="hidden md:block border-t" style={{ borderColor: '#38b100ff' }}>
      <div ref={menuRef} className="flex items-center justify-center gap-1 lg:gap-3 py-2 px-4 flex-wrap">
        <button type="button" className={`${claseItem} flex items-center gap-1.5`} onClick={() => ir('/')}>
          <Home className="h-4 w-4" /> Inicio
        </button>

        {LINKS_SIMPLES_ANTES.map((l) => (
          <button key={l.path} type="button" className={claseItem} onClick={() => ir(l.path)}>{l.label}</button>
        ))}

        {grupos.map((g) => (
          <div
            key={g.titulo}
            className="relative"
            onMouseEnter={() => setAbierto(g.titulo)}
            onMouseLeave={() => setAbierto(null)}
          >
            <button
              type="button"
              className={`${claseItem} flex items-center gap-1`}
              onClick={() => setAbierto(abierto === g.titulo ? null : g.titulo)}
              aria-expanded={abierto === g.titulo}
            >
              {g.titulo} <ChevronDown className="h-4 w-4" />
            </button>
            {abierto === g.titulo && g.opciones.length > 0 && (
              <div className="absolute left-0 top-full z-50 pt-1">
                <div className="min-w-52 max-h-80 overflow-y-auto bg-white border border-slate-200 rounded-lg shadow-lg py-1 text-left">
                  {g.opciones.map((o) => (
                    <button
                      key={o.path}
                      type="button"
                      className="block w-full text-left px-4 py-2 text-sm text-slate-700 hover:bg-[#D0E1F9]"
                      onClick={() => ir(o.path)}
                    >
                      {o.label}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}

        {LINKS_SIMPLES_DESPUES.map((l) => (
          <button key={l.path} type="button" className={claseItem} onClick={() => ir(l.path)}>{l.label}</button>
        ))}
      </div>
    </nav>
  );
}

export function MenuMovil({ onNavegar }) {
  const grupos = useOpcionesMenu();
  const [abierto, setAbierto] = useState(null);

  const claseMovil = 'block w-full text-left px-3 py-2.5 rounded-md text-sm font-medium text-black hover:bg-slate-100';

  return (
    <div className="flex flex-col text-left">
      <button type="button" className={`${claseMovil} flex items-center gap-2`} onClick={() => onNavegar('/')}>
        <Home className="h-4 w-4" /> Inicio
      </button>
      {LINKS_SIMPLES_ANTES.map((l) => (
        <button key={l.path} type="button" className={claseMovil} onClick={() => onNavegar(l.path)}>{l.label}</button>
      ))}
      {grupos.map((g) => (
        <div key={g.titulo}>
          <button
            type="button"
            className={`${claseMovil} flex items-center justify-between`}
            onClick={() => setAbierto(abierto === g.titulo ? null : g.titulo)}
            aria-expanded={abierto === g.titulo}
          >
            {g.titulo}
            <ChevronDown className={`h-4 w-4 transition-transform ${abierto === g.titulo ? 'rotate-180' : ''}`} />
          </button>
          {abierto === g.titulo && (
            <div className="pl-4 max-h-64 overflow-y-auto">
              {g.opciones.map((o) => (
                <button key={o.path} type="button" className="block w-full text-left px-3 py-2 text-sm text-slate-600" onClick={() => onNavegar(o.path)}>
                  {o.label}
                </button>
              ))}
            </div>
          )}
        </div>
      ))}
      {LINKS_SIMPLES_DESPUES.map((l) => (
        <button key={l.path} type="button" className={claseMovil} onClick={() => onNavegar(l.path)}>{l.label}</button>
      ))}
    </div>
  );
}
