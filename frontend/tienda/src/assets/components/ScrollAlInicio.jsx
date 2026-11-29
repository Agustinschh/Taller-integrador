import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

// Al cambiar de página (o de filtro en el catálogo) la vista vuelve arriba
export default function ScrollAlInicio() {
  const { pathname, search } = useLocation();

  useEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
  }, [pathname, search]);

  return null;
}
