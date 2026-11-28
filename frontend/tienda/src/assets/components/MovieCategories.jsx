import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Film } from 'lucide-react';
import API_BASE_URL from '../../config';

/*
 * Seccion "Comprar por pelicula" del inicio. Muestra las peliculas de la
 * tabla pelicula que tienen mas productos, con la imagen de uno de ellos.
 */
export default function MovieCategories({ products = [], maximo = 8 }) {
  const navigate = useNavigate();
  const [peliculas, setPeliculas] = useState([]);

  useEffect(() => {
    fetch(`${API_BASE_URL}/peliculas/`)
      .then((r) => (r.ok ? r.json() : []))
      .then(setPeliculas)
      .catch(() => setPeliculas([]));
  }, []);

  const tarjetas = peliculas
    .map((p) => {
      const suyos = products.filter((prod) => prod.pelicula_saga === p.nombre);
      const conImagen = suyos.find((prod) => prod.imagen);
      return { ...p, cantidad: suyos.length, imagen: conImagen?.imagen };
    })
    .filter((p) => p.cantidad > 0)
    .sort((a, b) => b.cantidad - a.cantidad)
    .slice(0, maximo);

  if (tarjetas.length === 0) return null;

  return (
    <section className="py-4 sm:py-6 lg:py-8 text-left">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between mb-4 sm:mb-6 gap-2">
        <div>
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-blue-600 mb-1">
            <Film className="h-3.5 w-3.5" />
            Tus sagas favoritas
          </div>
          <h2 className="text-xl sm:text-2xl lg:text-3xl font-extrabold text-slate-900 tracking-tight">
            Comprar por Película
          </h2>
        </div>
        <button
          type="button"
          onClick={() => navigate('/productos')}
          className="text-sm font-semibold text-[#4D648D] hover:underline self-start sm:self-auto"
        >
          Ver todo el catálogo
        </button>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3 sm:gap-5">
        {tarjetas.map((p) => (
          <button
            key={p.id}
            type="button"
            onClick={() => navigate(`/productos?pelicula=${encodeURIComponent(p.nombre)}`)}
            className="group relative overflow-hidden rounded-2xl border border-slate-200 bg-white text-left transition-all duration-300 hover:-translate-y-1 hover:shadow-xl"
          >
            <div className="aspect-[4/3] bg-slate-50 flex items-center justify-center p-3">
              {p.imagen ? (
                <img src={p.imagen} alt={p.nombre} className="h-full w-full object-contain group-hover:scale-105 transition-transform duration-300" loading="lazy" />
              ) : (
                <Film className="h-10 w-10 text-slate-300" />
              )}
            </div>
            <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100">
              <div>
                <h3 className="font-bold text-slate-900 text-sm sm:text-base">{p.nombre}</h3>
                <p className="text-xs text-slate-500">{p.cantidad} {p.cantidad === 1 ? 'producto' : 'productos'}</p>
              </div>
              <ArrowRight className="h-4 w-4 text-slate-400 group-hover:text-blue-600 group-hover:translate-x-1 transition-all" />
            </div>
          </button>
        ))}
      </div>
    </section>
  );
}
