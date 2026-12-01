import { Input } from './ui/input';
import { PROVINCIAS } from '../../services/direccionEnvio';

// Campos de la dirección de envío. Controlado: recibe la dirección, los
// errores por campo y una función para cambiar un campo.
export default function FormularioDireccion({ direccion, errores = {}, onCambiar }) {
  const cambiar = (e) => onCambiar(e.target.name, e.target.value);
  const borde = (campo) => (errores[campo] ? 'border-red-500' : '');
  const error = (campo) => errores[campo] && <p className="text-red-600 text-xs mt-1 text-left">{errores[campo]}</p>;
  const etiqueta = 'block text-xs font-semibold text-slate-700 mb-1 text-left';

  return (
    <div className="grid grid-cols-3 gap-2">
      <div className="col-span-2">
        <label htmlFor="direccion" className={etiqueta}>Calle y número</label>
        <Input id="direccion" name="direccion" value={direccion.direccion} onChange={cambiar}
          placeholder="Ej: San Martín 123" maxLength={150} className={`h-9 text-sm bg-white ${borde('direccion')}`} />
        {error('direccion')}
      </div>
      <div>
        <label htmlFor="departamento" className={etiqueta}>Piso/Depto.</label>
        <Input id="departamento" name="departamento" value={direccion.departamento} onChange={cambiar}
          placeholder="Opcional" maxLength={30} className="h-9 text-sm bg-white" />
      </div>
      <div className="col-span-3">
        <label htmlFor="localidad" className={etiqueta}>Localidad</label>
        <Input id="localidad" name="localidad" value={direccion.localidad} onChange={cambiar}
          placeholder="Ej: Concepción del Uruguay" maxLength={80} className={`h-9 text-sm bg-white ${borde('localidad')}`} />
        {error('localidad')}
      </div>
      <div className="col-span-2">
        <label htmlFor="provincia" className={etiqueta}>Provincia</label>
        <select id="provincia" name="provincia" value={direccion.provincia} onChange={cambiar}
          className={`w-full h-9 rounded-md border px-2 text-sm bg-white ${errores.provincia ? 'border-red-500' : 'border-input'}`}>
          <option value="">Elegí una provincia</option>
          {PROVINCIAS.map((p) => <option key={p} value={p}>{p}</option>)}
        </select>
        {error('provincia')}
      </div>
      <div>
        <label htmlFor="codigo_postal" className={etiqueta}>Cód. postal</label>
        <Input id="codigo_postal" name="codigo_postal" value={direccion.codigo_postal} onChange={cambiar}
          placeholder="Ej: 3260" maxLength={10} className={`h-9 text-sm bg-white ${borde('codigo_postal')}`} />
        {error('codigo_postal')}
      </div>
    </div>
  );
}
