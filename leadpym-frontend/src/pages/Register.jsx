import React, { useState } from 'react';
import { Link } from 'react-router-dom';

function Register({ onRegisterSuccess, onError }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    onError(null);

    try {
      const response = await fetch('http://127.0.0.1:5000/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.msg || 'Falha no cadastro.');
      }
      
      onRegisterSuccess(); // Avisa o App.jsx que o cadastro deu certo
    } catch (err) {
      onError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="card" style={{minWidth: '400px'}}>
      <img src="/logo.png" alt="Leadpym Logo" style={{ height: '60px', marginBottom: '1rem' }} />
      <h2 style={{marginTop: 0}}>Criar Conta</h2>
      <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem', width: '80%' }}>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Seu melhor e-mail"
          required
        />
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Crie uma senha forte"
          required
        />
        <button type="submit" disabled={isLoading}>
          {isLoading ? 'Criando...' : 'Criar minha conta'}
        </button>
      </form>
        <p style={{ marginTop: '2rem', fontSize: '0.9em' }}>
        Já tem uma conta? <Link to="/">Faça login</Link>
      </p>
    </div>
  );
}

export default Register;