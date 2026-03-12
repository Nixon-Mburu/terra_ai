import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Routes, Route } from 'react-router-dom'
import './polyfills'
import './styles/index.css'
import App from './App.jsx'
import FrontPage from './pages/FrontPage.jsx'
import logo from './assets/logo.png'

function AppWrapper() {
  return (
    <Routes>
      <Route path="/frontpage" element={<FrontPage />} />
      <Route path="/" element={<Navigate to="/frontpage" replace />} />
      <Route path="/landingpage" element={<App />} />
      <Route path="/designpage" element={<App />} />
      <Route path="/site-analytics" element={<App />} />
    </Routes>
  )
}

// Update favicon to use TerraAI logo
const favicon = document.querySelector("link[rel='icon']")
if (favicon) {
  favicon.href = logo
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <AppWrapper />
    </BrowserRouter>
  </StrictMode>,
)
