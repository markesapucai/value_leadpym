import React, { useState } from 'react';
import { Link } from 'react-router-dom';

function Login({ onLoginSuccess, onError = () => { } }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    onError(null);

    try {
      const response = await fetch('http://127.0.0.1:5000/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.msg || 'Falha no login.');
      }

      onLoginSuccess(data.access_token);
    } catch (err) {
      console.error("!!!!!!!!!! ERRO CAPTURADO NO HANDLESUBMIT !!!!!!!!!!");
      console.error(err);
      onError(err.message);
    } finally {
      setIsLoading(false);
    }
  };
  const darkInputStyle = {
    backgroundColor: '#2d2d2d', // Fundo mais suave
    color: '#EFEFEF', // Texto mais suave
    border: '1px solid #555', // Borda sutil
    borderRadius: '8px', // Bordas arredondadas (como você pediu)
    padding: '0.75rem 1rem', // AUMENTADO: Mais "respiro"
    fontSize: '0.95rem', // AUMENTADO: Mais legível
    width: 'auto', // Deixa o select se ajustar
    minWidth: '190px' // Garante um tamanho mínimo
  };
  return (
    <div className="card" style={{ minWidth: '400px' }}>
      <img src="/logo.png" alt="Leadpym Logo" style={{ height: '60px', marginBottom: '1rem' }} />
      <h2 style={{ marginTop: 0 }}>Acessar Plataforma</h2>
      <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem', width: '80%' }}>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Seu e-mail"
          style={darkInputStyle}
          required
        />
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Sua senha"
          style={darkInputStyle}
          required
        />
        <button type="submit" disabled={isLoading}>
          {isLoading ? 'Entrando...' : 'Entrar'}
        </button>
      </form>
      <p style={{ marginTop: '2rem', fontSize: '0.9em' }}>
        Não tem uma conta? <Link to="/register">Cadastre-se</Link>
      </p>
    </div>
  );
}

export default Login;