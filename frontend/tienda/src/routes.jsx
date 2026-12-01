// src/routes.jsx
import { Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import Inicio from "./assets/pages/Inicio";
import Carrito from "./assets/pages/Carrito";
import Checkout from "./assets/pages/Checkout";
import Login from "./assets/pages/Login";
import ProductoDetalle from "./assets/pages/ProductoDetalle";
import Deseados from "./assets/pages/Deseados";
import Registro from "./assets/pages/Registro";
import Catalogo from "./assets/pages/Catalogo";
import TodasOfertas from "./assets/pages/TodasOfertas";
import Combos from "./assets/pages/Combos";
import HistorialCompras from "./assets/pages/HistorialCompras";
import MiCuenta from "./assets/pages/MiCuenta";
import OrdenDetalle from "./assets/pages/OrdenDetalle";
import EstadoPago from "./assets/pages/EstadoPago"; 
import AdminDashboard from "./assets/pages/AdminDashboard";

// Rutas viejas del catalogo: redirigen a /productos manteniendo los filtros
const RedirigirCatalogo = () => {
  const { search } = useLocation();
  return <Navigate to={`/productos${search}`} replace />;
};

const RedirigirCategoria = () => {
  const { categoriaNombre } = useParams();
  const nombre = (categoriaNombre || '').replace(/-/g, ' ');
  return <Navigate to={`/productos?categoria=${encodeURIComponent(nombre)}`} replace />;
};

const Rutas = () => (
  <Routes>
    <Route path="/" element={<Inicio />} />
    <Route path="/productos" element={<Catalogo />} />
    <Route path="/TodosProductos" element={<RedirigirCatalogo />} />
    <Route path="/destacados" element={<Navigate to="/productos?destacados=true" replace />} />
    <Route path="/TodasOfertas" element={<TodasOfertas />} />
    <Route path="/combos" element={<Combos />} />
    <Route path="/Combos" element={<Combos />} />
    <Route path="/producto/:id" element={<ProductoDetalle />} />
    <Route path="/carrito" element={<Carrito />} />
    <Route path="/checkout" element={<Checkout />} />
    <Route path="/categoria/:categoriaNombre" element={<RedirigirCategoria />} />    
    <Route path="/login" element={<Login />} />
    <Route path="/deseados" element={<Deseados />} />
    <Route path="/registro" element={<Registro />} />
    <Route path="/historial-compras" element={<HistorialCompras />} />
    <Route path="/mi-cuenta" element={<MiCuenta />} />
    <Route path="/orden/:id" element={<OrdenDetalle />} />
    <Route path="/admin/productos" element={<AdminDashboard />} />
    <Route path="/admin-dashboard" element={<AdminDashboard />} />
    <Route path="/pago/procesar/:ordenId" element={<EstadoPago />} />
    <Route path="/pago/exitoso" element={<EstadoPago />} />
    <Route path="/pago/fallido" element={<EstadoPago />} />
    <Route path="/pago/pendiente" element={<EstadoPago />} />
  </Routes>
);

export default Rutas;