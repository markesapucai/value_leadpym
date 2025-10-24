import React from 'react';
import { Outlet, Navigate, useLocation } from 'react-router-dom';

// Este componente agora é o "GUARDIÃO"
const ProtectedLayout = ({ isAuthenticated }) => {
    const location = useLocation();

    if (!isAuthenticated) {
        // Se não está logado, manda para o login
        return <Navigate to="/login" state={{ from: location }} replace />;
    }

    // Se está logado, renderiza a página filha (HomePage, ConfigPage, etc.)
    return (
        <div className="layout-protegido-principal">
            {/* Você pode ter uma Sidebar aqui se quiser */}
            <Outlet /> {/* Renderiza a rota filha */}
        </div>
    );
};

export default ProtectedLayout;