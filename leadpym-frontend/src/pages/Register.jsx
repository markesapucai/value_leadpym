import React, { useState, useMemo } from 'react';
import { Link } from 'react-router-dom';

// --- [NOVO V5.5] Componente de Requisitos da Senha (O "Textinho") ---
const PasswordRequirements = ({ rules }) => {
  // Helper para mostrar o ícone certo
  const RequirementItem = ({ isMet, text }) => (
    <li style={{ 
      color: isMet ? 'var(--cor-sucesso-verde)' : 'var(--cor-texto-claro)', 
      opacity: isMet ? 1 : 0.7,
      fontSize: '0.9rem' 
    }}>
      {isMet ? '✅' : '❌'} {text}
    </li>
  );

  return (
    <ul style={{ 
      listStyleType: 'none', 
      paddingLeft: 0, 
      margin: '0.5rem 0 0 0',
      textAlign: 'left',
      width: '100%' 
    }}>
      <RequirementItem isMet={rules.length} text="Mínimo de 8 caracteres" />
      <RequirementItem isMet={rules.uppercase} text="Uma letra maiúscula (A-Z)" />
      <RequirementItem isMet={rules.lowercase} text="Uma letra minúscula (a-z)" />
      <RequirementItem isMet={rules.number} text="Um número (0-9)" />
    </ul>
  );
};

// --- [NOVO V5.5] Componente da Barra de Força (A "Barrinha") ---
const PasswordStrengthMeter = ({ score }) => {
  const colors = [
    'var(--cor-erro-vermelho)',  // 0, 1 (Fraca)
    '#FFA500',                  // 2 (Média)
    '#E0D44A',                  // 3 (Boa)
    'var(--cor-sucesso-verde)'  // 4 (Forte)
  ];
  
  // Define a cor e a largura com base no "score" (0-4)
  const strength = {
    score: score,
    color: colors[Math.max(0, score - 1)], // Score 0 e 1 = vermelho
    width: `${Math.max(1, score) * 25}%` // 25%, 50%, 75%, 100%
  };
  
  if (score === 0) {
    // Caso especial para senha vazia (não mostra a barra)
    return null; 
  }

  return (
    <div style={{ 
      height: '8px', 
      width: '100%', 
      backgroundColor: '#333', 
      borderRadius: '4px', 
      overflow: 'hidden',
      marginTop: '1rem' 
    }}>
      <div style={{
        height: '100%',
        width: strength.width,
        backgroundColor: strength.color,
        transition: 'all 0.3s ease-in-out'
      }} />
    </div>
  );
};


function Register({ onRegisterSuccess, onError }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  
  // --- [ATUALIZADO V5.5] Estado de Validação Granular ---
  const [validationRules, setValidationRules] = useState({
    length: false,
    uppercase: false,
    lowercase: false,
    number: false,
  });
  // Salva o "score" (0-4) para a barrinha
  const passwordScore = useMemo(() => {
    return Object.values(validationRules).filter(Boolean).length;
  }, [validationRules]);
  // --- [FIM DA ATUALIZAÇÃO] ---


  // --- [ATUALIZADO V5.5] Validação em Tempo Real ---
  const handlePasswordChange = (e) => {
    const newPassword = e.target.value;
    setPassword(newPassword);

    // Valida em tempo real e atualiza o estado
    const newRules = {
      length: newPassword.length >= 8,
      uppercase: /[A-Z]/.test(newPassword),
      lowercase: /[a-z]/.test(newPassword),
      number: /[0-9]/.test(newPassword),
    };
    setValidationRules(newRules);
  };
  // --- [FIM DA ATUALIZAÇÃO] ---

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    onError(null);

    // --- [ATUALIZADO V5.5] Validação no Submit ---
    // Verifica se TODAS as regras (true) no objeto
    const isPasswordValid = Object.values(validationRules).every(Boolean);

    if (!isPasswordValid) {
      onError("Por favor, crie uma senha que atenda a todos os requisitos.");
      setIsLoading(false);
      return; // Para a submissão se a senha for fraca
    }
    // --- [FIM DA ATUALIZAÇÃO] ---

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
      
      onRegisterSuccess();
    } catch (err) {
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
    <div className="card" style={{minWidth: '400px'}}>
      <img src="/logo.png" alt="Leadpym Logo" style={{ height: '60px', marginBottom: '1rem' }} />
      <h2 style={{marginTop: 0}}>Criar Conta</h2>
      
      <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem', width: '80%' }}>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Seu melhor e-mail"
          style={darkInputStyle}
          required
        />
        <input
          type="password"
          value={password}
          onChange={handlePasswordChange} // <-- [ATUALIZADO] Usa o novo handler
          placeholder="Crie uma senha forte"
          style={darkInputStyle}
          required
        />
        
        {/* --- [NOVO V5.5] "Textinho" e "Barrinha" --- */}
        {/* Mostra a barra de força SÓ se o usuário começou a digitar */}
        {password.length > 0 && (
          <PasswordStrengthMeter score={passwordScore} />
        )}

        {/* Mostra os requisitos (o "textinho") */}
        <PasswordRequirements rules={validationRules} />
        {/* --- [FIM DA MUDANÇA] --- */}
        
        <button type="submit" disabled={isLoading}>
          {isLoading ? 'Criando...' : 'Criar minha conta'}
        </button>
      </form>
        <p style={{ marginTop: '2rem', fontSize: '0.9em' }}>
        Já tem uma conta? <Link to="/login">Faça login</Link>
      </p>
    </div>
  );
}

export default Register;