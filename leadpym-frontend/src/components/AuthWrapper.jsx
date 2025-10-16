import React, { useState, useEffect } from 'react';
import { Routes, Route, useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';

// Importe todos os seus componentes de página aqui
import ProtectedLayout from './ProtectedLayout'; // O layout que criamos
import HomePage from './HomePage';             // A página que decide entre Upload/Dashboard
import ConfigPage from './ConfigPage';
import Login from './Login';
import Register from './Register';

function AuthWrapper() {
    const [isAuthenticated, setIsAuthenticated] = useState(!!localStorage.getItem('authToken'));
    const navigate = useNavigate();

    // Funções de controle
    const handleLoginSuccess = (token) => {
        localStorage.setItem('authToken', token);
        setIsAuthenticated(true);
        navigate('/app');
    };

    const handleRegisterSuccess = () => {
        toast.success("Registro realizado com sucesso! Faça o login para continuar.");
        navigate('/login');
    };

    const handleError = (errorMessage) => {
        toast.error(errorMessage || "Ocorreu um erro.");
    };
    
    // Este efeito garante que, se o token sumir, o estado de autenticação seja atualizado
    useEffect(() => {
        const checkAuth = () => {
            setIsAuthenticated(!!localStorage.getItem('authToken'));
        };
        // Ouve por mudanças no storage (útil se o logout acontecer em outra aba)
        window.addEventListener('storage', checkAuth);
        return () => window.removeEventListener('storage', checkAuth);
    }, []);


    return (
        <Routes>
            {/* Rotas Públicas */}
            <Route path="/login" element={<Login onLoginSuccess={handleLoginSuccess} onError={handleError} />} />
            <Route path="/register" element={<Register onRegisterSuccess={handleRegisterSuccess} onError={handleError} />} />

            {/* Rotas Protegidas */}
            <Route path="/" element={isAuthenticated ? <ProtectedLayout /> : <Login onLoginSuccess={handleLoginSuccess} />} >
                <Route path="app" element={<HomePage />} />
                <Route path="configuracoes" element={<ConfigPage />} />
                <Route index element={<HomePage />} />
            </Route>

            {/* Rota Padrão: se não achar nada, manda para o login */}
            <Route path="*" element={<Login onLoginSuccess={handleLoginSuccess} />} />
        </Routes>
    );
}

export default AuthWrapper;