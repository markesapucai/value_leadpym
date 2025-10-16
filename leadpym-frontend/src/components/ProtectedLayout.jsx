import React from 'react';
import { Outlet, Link, useNavigate } from 'react-router-dom';

function ProtectedLayout() {
    const navigate = useNavigate();

    const handleLogout = () => {
        localStorage.removeItem('authToken');
        navigate('/login');
    };

    return (
        <div className="app-container">
            <nav style={{ position: 'absolute', top: 20, right: 20, display: 'flex', gap: '1rem', alignItems: 'center' }}>
                {/* Link para voltar ao Dashboard */}
                <Link to="/app" style={{ color: 'var(--cor-texto-secundario)', textDecoration: 'none' }}>
                    Dashboard
                </Link>
                <Link to="/configuracoes" style={{ color: 'var(--cor-texto-secundario)', textDecoration: 'none' }}>
                    Configurações
                </Link>
                <button onClick={handleLogout} className="logout-button">Sair</button>
            </nav>

            {/* O Outlet é o espaço onde as páginas filhas serão renderizadas */}
            <Outlet />
        </div>
    );
}

export default ProtectedLayout;