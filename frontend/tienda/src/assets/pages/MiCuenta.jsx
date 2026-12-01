import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { User, Mail, CheckCircle2 } from 'lucide-react';
import { perfilService } from '../../services/perfilService';

const CAMPOS = [
  { nombre: 'first_name', etiqueta: 'Nombre' },
  { nombre: 'last_name', etiqueta: 'Apellido' },
  { nombre: 'direccion', etiqueta: 'Dirección', placeholder: 'Calle y número' },
  { nombre: 'codigo_postal', etiqueta: 'Código postal', placeholder: 'Ej: 3260' },
];

// Pantalla para ver y editar los datos de contacto que el cliente cargó al registrarse
export default function MiCuenta() {
  const navigate = useNavigate();
  const [datos, setDatos] = useState(null);
  const [email, setEmail] = useState('');
  const [errores, setErrores] = useState({});
  const [guardando, setGuardando] = useState(false);
  const [guardado, setGuardado] = useState(false);
  const [errorCarga, setErrorCarga] = useState('');

  useEffect(() => {
    if (!localStorage.getItem('access_token')) {
      navigate('/login');
      return;
    }
    perfilService.obtener()
      .then((p) => {
        setEmail(p.email);
        setDatos({
          first_name: p.first_name || '', last_name: p.last_name || '',
          direccion: p.direccion || '', codigo_postal: p.codigo_postal || '',
        });
      })
      .catch(() => setErrorCarga('No se pudieron cargar tus datos. Volvé a iniciar sesión.'));
  }, [navigate]);

  const cambiar = (e) => {
    const { name, value } = e.target;
    setDatos((prev) => ({ ...prev, [name]: value }));
    setErrores((prev) => ({ ...prev, [name]: undefined }));
    setGuardado(false);
  };

  const guardar = async (e) => {
    e.preventDefault();
    const faltantes = {};
    CAMPOS.forEach(({ nombre }) => {
      if (!datos[nombre].trim()) faltantes[nombre] = ['Este campo es obligatorio.'];
    });
    if (Object.keys(faltantes).length) {
      setErrores(faltantes);
      return;
    }
    setGuardando(true);
    const r = await perfilService.actualizar(datos);
    setGuardando(false);
    if (r.ok) {
      setGuardado(true);
    } else {
      setErrores(r.errores || {});
    }
  };

  if (errorCarga) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center">
        <p className="text-red-600 mb-4">{errorCarga}</p>
        <Button onClick={() => navigate('/login')}>Iniciar sesión</Button>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-xl mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-6" style={{ color: '#283655' }}>Mi cuenta</h1>
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2" style={{ color: '#283655' }}>
              <User className="h-5 w-5" />
              Datos de contacto
            </CardTitle>
          </CardHeader>
          <CardContent>
            {!datos ? (
              <p className="text-gray-500">Cargando tus datos...</p>
            ) : (
              <form onSubmit={guardar} className="space-y-4" noValidate>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
                  <div className="flex items-center gap-2 h-10 px-3 rounded-md border bg-gray-100 text-gray-600">
                    <Mail className="h-4 w-4" />
                    <span className="truncate">{email}</span>
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    El email no se puede cambiar porque es tu usuario para iniciar sesión.
                  </p>
                </div>

                {CAMPOS.map(({ nombre, etiqueta, placeholder }) => (
                  <div key={nombre}>
                    <label htmlFor={nombre} className="block text-sm font-medium text-gray-700 mb-1">
                      {etiqueta}
                    </label>
                    <Input
                      id={nombre}
                      name={nombre}
                      value={datos[nombre]}
                      onChange={cambiar}
                      placeholder={placeholder}
                      className={errores[nombre] ? 'border-red-500' : ''}
                    />
                    {errores[nombre] && <p className="text-red-600 text-xs mt-1">{errores[nombre][0]}</p>}
                  </div>
                ))}

                {guardado && (
                  <p className="flex items-center gap-2 text-sm text-green-700 bg-green-50 border border-green-200 rounded-md p-2">
                    <CheckCircle2 className="h-4 w-4" />
                    Tus datos se guardaron.
                  </p>
                )}

                <Button
                  type="submit"
                  disabled={guardando}
                  className="w-full text-white"
                  style={{ backgroundColor: '#283655' }}
                >
                  {guardando ? 'Guardando...' : 'Guardar cambios'}
                </Button>
              </form>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
