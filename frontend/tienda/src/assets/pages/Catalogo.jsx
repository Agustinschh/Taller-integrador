import { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { SlidersHorizontal, X } from 'lucide-react';
import ProductCard from '../components/ProductCard';
import API_BASE_URL from '../../config';

// Filtros que se guardan en la URL (por ejemplo /productos?edad=18%2B+Adultos)
const FILTROS = ['search', 'categoria', 'edad', 'pelicula', 'precio_min', 'precio_max', 'en_stock', 'destacados'];

const ORDENES = {
  nombre: { label: 'Nombre A-Z', fn: (a, b) => a.nombre.localeCompare(b.nombre) },
  precio_asc: { label: 'Precio: menor a mayor', fn: (a, b) => Number(a.precio_oferta || a.precio) - Number(b.precio_oferta || b.precio) },
  precio_desc: { label: 'Precio: mayor a menor', fn: (a, b) => Number(b.precio_oferta || b.precio) - Number(a.precio_oferta || a.precio) },
  nuevos: { label: 'Más nuevos', fn: (a, b) => new Date(b.creado) - new Date(a.creado) },
};

const GrupoFiltro = ({ titulo, children }) => (
  <div className="border-b border-slate-200 pb-4">
    <h3 className="text-sm font-semibold text-[#283655] mb-2">{titulo}</h3>
    {children}
  </div>
);

const Opcion = ({ activa, onClick, children }) => (
  <button
    type="button"
    onClick={onClick}
    className={`block w-full text-left text-sm px-2 py-1.5 rounded-md transition-colors ${
      activa ? 'bg-[#283655] text-white font-medium' : 'text-slate-600 hover:bg-slate-100'
    }`}
  >
    {children}
  </button>
);

const Catalogo = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [productos, setProductos] = useState([]);
  const [categorias, setCategorias] = useState([]);
  const [edades, setEdades] = useState([]);
  const [peliculas, setPeliculas] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [orden, setOrden] = useState(() => (ORDENES[searchParams.get('orden')] ? searchParams.get('orden') : 'nombre'));
  const [filtrosAbiertos, setFiltrosAbiertos] = useState(false);
  const [precioMin, setPrecioMin] = useState(searchParams.get('precio_min') || '');
  const [precioMax, setPrecioMax] = useState(searchParams.get('precio_max') || '');

  const filtro = (nombre) => searchParams.get(nombre) || '';

  // Opciones de los filtros: salen de la base de datos
  useEffect(() => {
    const cargar = async (url, setter) => {
      try {
        const r = await fetch(`${API_BASE_URL}/${url}`);
        if (r.ok) setter(await r.json());
      } catch {
        setter([]);
      }
    };
    cargar('categorias/?con_productos=true', setCategorias);
    cargar('edades/', setEdades);
    cargar('peliculas/', setPeliculas);
  }, []);

  // Productos segun los filtros de la URL
  useEffect(() => {
    const params = new URLSearchParams();
    if (filtro('search')) params.append('search', filtro('search'));
    if (filtro('categoria')) params.append('categoria', filtro('categoria'));
    if (filtro('edad')) params.append('edad', filtro('edad'));
    if (filtro('pelicula')) params.append('pelicula', filtro('pelicula'));
    if (filtro('precio_min')) params.append('precio_min', filtro('precio_min'));
    if (filtro('precio_max')) params.append('precio_max', filtro('precio_max'));
    if (filtro('en_stock') === 'true') params.append('en_stock', 'true');
    if (filtro('destacados') === 'true') params.append('destacado', 'true');

    setLoading(true);
    setError('');
    fetch(`${API_BASE_URL}/productos/?${params.toString()}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((data) => setProductos(Array.isArray(data) ? data : []))
      .catch(() => setError('No se pudieron cargar los productos.'))
      .finally(() => setLoading(false));
    setPrecioMin(filtro('precio_min'));
    setPrecioMax(filtro('precio_max'));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  const cambiarFiltro = (nombre, valor) => {
    const nuevos = new URLSearchParams(searchParams);
    if (valor && nuevos.get(nombre) !== valor) nuevos.set(nombre, valor);
    else nuevos.delete(nombre);
    setSearchParams(nuevos);
  };

  const aplicarPrecio = (e) => {
    e.preventDefault();
    const nuevos = new URLSearchParams(searchParams);
    precioMin ? nuevos.set('precio_min', precioMin) : nuevos.delete('precio_min');
    precioMax ? nuevos.set('precio_max', precioMax) : nuevos.delete('precio_max');
    setSearchParams(nuevos);
  };

  const limpiar = () => setSearchParams({});

  const productosOrdenados = useMemo(
    () => [...productos].sort(ORDENES[orden].fn),
    [productos, orden]
  );

  const etiquetas = {
    search: (v) => `Búsqueda: ${v}`,
    categoria: (v) => v,
    edad: (v) => `Edad: ${v}`,
    pelicula: (v) => `Película: ${v}`,
    precio_min: (v) => `Desde $${v}`,
    precio_max: (v) => `Hasta $${v}`,
    en_stock: () => 'Con stock',
    destacados: () => 'Destacados',
  };
  const activos = FILTROS.filter((f) => filtro(f));

  const titulo =
    filtro('categoria') || filtro('pelicula') ||
    (filtro('edad') && `Para ${filtro('edad')}`) ||
    (filtro('destacados') && 'Productos destacados') ||
    (filtro('search') && `Resultados para "${filtro('search')}"`) ||
    'Todos los productos';

  const panelFiltros = (
    <div className="space-y-4">
      <GrupoFiltro titulo="Categoría">
        <div className="max-h-56 overflow-y-auto pr-1">
          {categorias.map((c) => (
            <Opcion key={c.id} activa={filtro('categoria') === c.nombre} onClick={() => cambiarFiltro('categoria', c.nombre)}>
              {c.nombre} <span className="opacity-60">({c.cantidad_productos})</span>
            </Opcion>
          ))}
        </div>
      </GrupoFiltro>

      <GrupoFiltro titulo="Edad">
        {edades.map((e) => (
          <Opcion key={e.id} activa={filtro('edad') === e.rango} onClick={() => cambiarFiltro('edad', e.rango)}>
            {e.rango}
          </Opcion>
        ))}
      </GrupoFiltro>

      <GrupoFiltro titulo="Película">
        <div className="max-h-56 overflow-y-auto pr-1">
          {peliculas.map((p) => (
            <Opcion key={p.id} activa={filtro('pelicula') === p.nombre} onClick={() => cambiarFiltro('pelicula', p.nombre)}>
              {p.nombre}
            </Opcion>
          ))}
        </div>
      </GrupoFiltro>

      <GrupoFiltro titulo="Precio">
        <form onSubmit={aplicarPrecio} className="flex items-center gap-2">
          <input
            type="number" min="0" placeholder="Mín" value={precioMin}
            onChange={(e) => setPrecioMin(e.target.value)}
            className="w-full border border-slate-300 rounded-md px-2 py-1.5 text-sm"
          />
          <input
            type="number" min="0" placeholder="Máx" value={precioMax}
            onChange={(e) => setPrecioMax(e.target.value)}
            className="w-full border border-slate-300 rounded-md px-2 py-1.5 text-sm"
          />
          <button type="submit" className="px-3 py-1.5 rounded-md text-sm text-white bg-[#283655]">Ir</button>
        </form>
      </GrupoFiltro>

      <label className="flex items-center gap-2 text-sm text-slate-600 cursor-pointer">
        <input
          type="checkbox"
          checked={filtro('en_stock') === 'true'}
          onChange={(e) => cambiarFiltro('en_stock', e.target.checked ? 'true' : '')}
        />
        Solo productos con stock
      </label>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50/50 py-6 sm:py-8 px-4 sm:px-6 lg:px-8 text-left">
      <div className="max-w-7xl mx-auto">
        {/* Encabezado */}
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3 mb-4">
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-[#283655]">{titulo}</h1>
            <p className="text-sm text-slate-500 mt-1">
              {loading ? 'Cargando...' : `${productos.length} ${productos.length === 1 ? 'producto' : 'productos'}`}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setFiltrosAbiertos(true)}
              className="lg:hidden flex items-center gap-2 px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
            >
              <SlidersHorizontal className="h-4 w-4" /> Filtros
            </button>
            <select
              value={orden}
              onChange={(e) => setOrden(e.target.value)}
              className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm"
            >
              {Object.entries(ORDENES).map(([k, o]) => (
                <option key={k} value={k}>{o.label}</option>
              ))}
            </select>
          </div>
        </div>

        {/* Filtros activos */}
        {activos.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 mb-4">
            {activos.map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => cambiarFiltro(f, '')}
                className="flex items-center gap-1 px-3 py-1 rounded-full bg-[#D0E1F9] text-[#283655] text-xs font-medium"
              >
                {etiquetas[f](filtro(f))} <X className="h-3 w-3" />
              </button>
            ))}
            <button type="button" onClick={limpiar} className="text-xs text-red-600 hover:underline">
              Limpiar filtros
            </button>
          </div>
        )}

        <div className="flex gap-6">
          {/* Columna de filtros (computadora) */}
          <aside className="hidden lg:block w-64 shrink-0">
            <div className="bg-white rounded-xl border border-slate-200 p-4 sticky top-4">{panelFiltros}</div>
          </aside>

          {/* Productos */}
          <main className="flex-1 min-w-0">
            {error && <p className="text-red-600 text-sm">{error}</p>}
            {!loading && !error && productos.length === 0 && (
              <div className="bg-white rounded-xl border border-slate-200 p-8 text-center">
                <p className="text-slate-600 mb-3">No hay productos que coincidan con los filtros elegidos.</p>
                <button type="button" onClick={limpiar} className="px-4 py-2 rounded-lg text-white bg-[#283655] text-sm">
                  Ver todos los productos
                </button>
              </div>
            )}
            <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-3 sm:gap-5">
              {productosOrdenados.map((p) => (
                <ProductCard key={p.id} product={p} />
              ))}
            </div>
          </main>
        </div>
      </div>

      {/* Panel de filtros (celular) */}
      {filtrosAbiertos && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-black/40" onClick={() => setFiltrosAbiertos(false)} />
          <div className="absolute left-0 top-0 h-full w-80 max-w-[85%] bg-white p-4 overflow-y-auto text-left">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-[#283655]">Filtros</h2>
              <button type="button" onClick={() => setFiltrosAbiertos(false)} aria-label="Cerrar filtros">
                <X className="h-5 w-5" />
              </button>
            </div>
            {panelFiltros}
            <button
              type="button"
              onClick={() => setFiltrosAbiertos(false)}
              className="mt-4 w-full py-2 rounded-lg text-white bg-[#283655] text-sm"
            >
              Ver {productos.length} productos
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default Catalogo;
