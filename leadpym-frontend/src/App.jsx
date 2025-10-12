// Em: src/App.jsx

import React, { useState } from 'react';
import UploadComponent from './components/UploadComponent';
import DashboardComponent from './components/DashboardComponent';

function App() {
  const [dashboardData, setDashboardData] = useState(null);
  const [error, setError] = useState(null); // Estado para guardar a mensagem de erro

  // Função que será chamada pelo UploadComponent quando o backend responder com SUCESSO
  const handleUploadSuccess = (data) => {
    setError(null); // Limpa qualquer erro anterior
    setDashboardData(data);
  };
  
  // Função para voltar para a tela de upload
  const handleReset = () => {
    setDashboardData(null);
    setError(null); // Limpa o erro ao resetar
  }

  return (
    <div className="app-container">
      {/* Se houver uma mensagem de erro, exiba-a */}
      {error && (
        <div style={{
          backgroundColor: 'rgba(255, 82, 82, 0.2)',
          color: '#ffcdd2',
          padding: '1rem',
          borderRadius: '8px',
          border: '1px solid #e57373',
          marginBottom: '2rem',
          maxWidth: '600px',
          textAlign: 'center',
          wordBreak: 'break-word' // Garante que mensagens longas não quebrem o layout
        }}>
          <strong>Erro:</strong> {error}
        </div>
      )}

      {/* Se não houver dados, mostre a tela de upload. Se houver, mostre o dashboard. */}
      {!dashboardData ? (
        <UploadComponent 
          onUploadSuccess={handleUploadSuccess} // CORRIGIDO: Agora o nome da função está correto
          onError={setError}                    // CONECTADO: Agora a função setError é passada
        />
      ) : (
        <DashboardComponent data={dashboardData} onReset={handleReset} />
      )}
    </div>
  );
}

export default App;