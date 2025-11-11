import React, { useState, useEffect } from 'react';
import { Routes, Route, useNavigate, Navigate, useLocation } from 'react-router-dom';
// --- Corrigindo seus imports de Toast ---
import { toast } from 'react-toastify'; 
// import { Toaster } from 'react-hot-toast'; // <-- DELETE ESTA LINHA

// Componentes
import Header from './components/Header';
import ProtectedLayout from './components/ProtectedLayout';

// Páginas (Com os caminhos corretos)
import LandingPage from './pages/landing-page';
import Login from './pages/Login';
import Register from './pages/Register';
import HomePage from './pages/HomePage';       // A página de Upload (image_efb91f.jpg)
import Dashboard from './pages/Dashboard';     // A página de Análise (com gráficos)
import ConfigPage from './pages/ConfigPage';   // A página de Configuração
import DREPage from './pages/DREPage';

function App() {
    const [isAuthenticated, setIsAuthenticated] = useState(!!localStorage.getItem('authToken'));
    const navigate = useNavigate();

    // --- LÓGICA DE AUTENTICAÇÃO (Movida do AuthWrapper) ---
    
    const handleLoginSuccess = (token) => {
        localStorage.setItem('authToken', token);
        setIsAuthenticated(true);
        navigate('/app/dashboard'); 
    };

    const handleRegisterSuccess = () => {
        toast.success("Registro realizado com sucesso! Faça o login.");
        navigate('/login');
    };
    
    const handleLogout = () => {
        localStorage.removeItem('authToken');
        setIsAuthenticated(false);
        toast.success("Logout realizado com sucesso!");
        navigate('/'); // Manda para a Landing Page
    };

    const handleError = (errorMessage) => {
        toast.error(errorMessage || "Ocorreu um erro.");
    };

    // Efeito para sincronizar abas (Opcional, mas bom)
    useEffect(() => {
        const checkAuth = () => setIsAuthenticated(!!localStorage.getItem('authToken'));
        window.addEventListener('storage', checkAuth);
        return () => window.removeEventListener('storage', checkAuth);
    }, []);

    const location = useLocation();
    // Detecta se estamos na raiz (Landing Page)
    const isLandingPage = location.pathname === '/';

    return (
        <div className="app-container">
            {/* O 'ToastContainer' foi para o main.jsx */}
            
            {/* ====================================================== */}
            {/* O HEADER UNIVERSAL - RENDERIZADO FORA DAS ROTAS */}
            {/* Ele recebe o estado 'isAuthenticated' e a função 'handleLogout' */}
            {/* E vai aparecer em TODAS as páginas */}
            <Header isAuthenticated={isAuthenticated} onLogout={handleLogout} location={location} />
            {/* ====================================================== */}

            <main className={isLandingPage ? "main-content-landing" : "main-content-app"}>
                <Routes>
                    {/* --- Rotas Públicas --- */}
                    <Route path="/" element={<LandingPage />} />
                    
                    <Route 
                        path="/login" 
                        element={isAuthenticated ? <Navigate to="/app" /> : <Login onLoginSuccess={handleLoginSuccess} onError={handleError} />} 
                    />
                    <Route 
                        path="/register" 
                        element={isAuthenticated ? <Navigate to="/app" /> : <Register onRegisterSuccess={handleRegisterSuccess} onError={handleError} />} 
                    />

                    {/* --- Rotas Protegidas (O "Ninho") --- */}
                    <Route path="/app" element={<ProtectedLayout isAuthenticated={isAuthenticated} />}>
                        
                        {/* /app -> renderiza HomePage (Upload) */}
                        <Route index element={<HomePage />} /> 
                        
                        {/* /app/dashboard -> renderiza Dashboard (Análise) */}
                        <Route path="dashboard" element={<Dashboard />} /> 
                        
                        {/* /app/configuracoes -> renderiza ConfigPage */}
                        <Route path="configuracoes" element={<ConfigPage />} />
                        
                        <Route path="dre" element={<DREPage />} />
                        
                    </Route>

                    {/* --- Rota de Fallback --- */}
                    <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
            </main>
        </div>
    );
}

export default App;