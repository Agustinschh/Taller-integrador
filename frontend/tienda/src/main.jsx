import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

// Si la imagen de un producto no carga (link roto o sin imagen), se muestra
// una imagen generica en lugar del icono de imagen rota.
const IMAGEN_GENERICA = '/placeholder-product.svg'
document.addEventListener('error', (e) => {
  const img = e.target
  if (img.tagName === 'IMG' && !img.src.endsWith(IMAGEN_GENERICA)) {
    img.src = IMAGEN_GENERICA
  }
}, true)

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
