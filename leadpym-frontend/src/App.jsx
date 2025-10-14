import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Link, useNavigate } from 'react-router-dom';
import UploadComponent from './components/UploadComponent';
import DashboardComponent from './components/DashboardComponent';
import Login from './components/Login';
import Register from './components/Register';
import ConfigPage from './components/ConfigPage';
import './index.css';
import { ToastContainer } from 'react-toastify';
import 'react-toastify/dist/ReactToastify.css';

// Componente "Guardião" que gerencia a lógica de login/logout e rotas
function AuthWrapper() {
  const navigate = useNavigate();
  const [token, setToken] = useState(localStorage.getItem('authToken'));
  const [dashboardData, setDashboardData] = useState(null);
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState('');

  // Efeito que roda uma vez para verificar se já existe um token
  useEffect(() => {
    const storedToken = localStorage.getItem('authToken');
    if (storedToken) {
      setToken(storedToken);
    }
  }, []);

  const handleLogin = (newToken) => {
    localStorage.setItem('authToken', newToken);
    setToken(newToken);
    setError(null);
    navigate('/app'); // Redireciona para a tela principal após login
  };
  
  const handleLogout = () => {
    localStorage.removeItem('authToken');
    setToken(null);
    setDashboardData(null);
    setError(null);
    navigate('/'); // Volta para a tela de login
  };

  const handleRegisterSuccess = () => {
    setError(null);
    setSuccessMessage('Cadastro realizado com sucesso! Faça seu login.');
    navigate('/'); // Leva o usuário para a tela de login após o cadastro
  };

  const handleUploadSuccess = (data) => {
    setError(null);
    setDashboardData(data);
  };
  
  const handleReset = () => {
    setDashboardData(null);
    setError(null);
  };
  
  // Limpa mensagens de sucesso/erro quando o usuário começa a digitar
  const clearMessages = () => {
    setError(null);
    setSuccessMessage('');
  };

  // Se não houver token, mostre as rotas de login/cadastro
  if (!token) {
    return (
      
      <div className="auth-container">
        {error && <div className="error-message">{error}</div>}
        {successMessage && <div className="success-message">{successMessage}</div>}
        <Routes>
          <Route path="/" element={<Login onLogin={handleLogin} onError={(err) => { clearMessages(); setError(err); }} />} />
          <Route path="/register" element={<Register onRegisterSuccess={handleRegisterSuccess} onError={(err) => { clearMessages(); setError(err); }} />} />
          <Route path="*" element={<Login onLogin={handleLogin} onError={(err) => { clearMessages(); setError(err); }} />} /> {/* Rota padrão */}
        </Routes>
      </div>
      
    );
  }

  // Se houver token, mostre a aplicação principal
  return (
    <div className="app-container">
    <nav style={{ position: 'absolute', top: 20, right: 20, display: 'flex', gap: '1rem', alignItems: 'center', flexDirection: 'row' }}>
      <Link to="/configuracoes" style={{ color: 'var(--cor-texto-secundario)', textDecoration: 'none' }}>
        Configurações
      </Link>
      <button onClick={handleLogout} className="logout-button">Sair</button>
    </nav>

    {error && <div className="error-message" style={{marginBottom: '1rem'}}>{error}</div>}
    
    {/* O Roteador agora controla o que é exibido */}
    <Routes>
      {/* Rota Principal: contém a sua lógica original */}
      <Route path="/app" element={
        !dashboardData ? (
          <UploadComponent 
            onUploadSuccess={handleUploadSuccess} 
            onError={setError}
          />
        ) : (
          <DashboardComponent data={dashboardData} onReset={handleReset} />
        )
      }/>

      <Route path="/configuracoes" element={<ConfigPage />} />
    </Routes>
  </div>
  );
}

// Componente principal que provê o roteador
function App() {
  return (
    <BrowserRouter>
    <ToastContainer
        position="top-right"
        autoClose={5000}
        hideProgressBar={false}
        newestOnTop={false}
        closeOnClick
        rtl={false}
        pauseOnFocusLoss
        draggable
        pauseOnHover
        theme="dark"
      />
      <AuthWrapper />
    </BrowserRouter>
  );
}

export default App;