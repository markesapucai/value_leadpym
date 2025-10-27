/* eslint-disable no-irregular-whitespace */
// Em: frontend/src/components/Header.jsx (OU ONDE ELE ESTIVER)

import { Link, useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';

function Header({ isAuthenticated, onLogout, location }) {
    const navigate = useNavigate();

    const handleLogout = () => {
        onLogout();
        toast.success("Logout realizado com sucesso!");
        navigate('/login');
    };

    const { pathname } = location;

    return (
        <header className="main-header">
            <nav style={{ display: 'flex', gap: '1rem', alignItems: 'center', width: '100%', justifyContent: 'space-between', padding: '0rem 5rem' }}>
                <Link to={isAuthenticated ? "/app" : "/"}>
                    <img src="/logo.png" alt="Leadpym Logo" style={{ height: '40px' }} />
                </Link>

                {/* --- A LÓGICA FOI INVERTIDA AQUI --- */}
                {isAuthenticated ? (
                    // 1. SE ESTÁ AUTENTICADO: Mostra Dashboard, Config e Sair
                    <>
                        <div style={{ display: 'flex', gap: '1vh' }}>
                            <Link to="/app" style={{ color: 'var(--cor-texto-secundario)', textDecoration: 'none' }}>
                                Upload
                            </Link>
                            <Link to="/app/dashboard" style={{ color: 'var(--cor-texto-secundario)', textDecoration: 'none' }}>
                                Dashboard
                            </Link>
                            <Link to="/app/configuracoes" style={{ color: 'var(--cor-texto-secundario)', textDecoration: 'none' }}>
                                Configurações
                            </Link>
                            <button onClick={handleLogout} className="nav-link logout-button">Sair</button>
                        </div>
                    </>
                ) : (
                    // 2. SE NÃO ESTÁ AUTENTICADO: Mostra Login e Começar Agora
                    <>
                        <div>
                            {pathname !== '/login' && (
                                <Link to="/login" className="nav-link">Login</Link>
                            )}

                            {/* Só mostra "Começar Agora" se NÃO estiver na página de Registro */}
                            {pathname !== '/register' && (
                                <Link to="/register" className="nav-link nav-button">Começar Agora</Link>
                            )}
                        </div>
                    </>
                )}
            </nav>
        </header>
    );
}

export default Header;