import React, { useState } from 'react';
import UploadComponent from './components/UploadComponent';
import DashboardComponent from './components/DashboardComponent';

function App() {
  const [dashboardData, setDashboardData] = useState(null);

  // Função que será chamada pelo UploadComponent quando o backend responder
  const handleUploadSuccess = (data) => {
    setDashboardData(data);
  };
  
  // Função para voltar para a tela de upload
  const handleReset = () => {
    setDashboardData(null);
  }

  return (
    <div className="app-container">
      {/* Se não houver dados, mostre a tela de upload. Se houver, mostre o dashboard. */}
      {!dashboardData ? (
        <UploadComponent onUploadSuccess={handleUploadSuccess} />
      ) : (
        <DashboardComponent data={dashboardData} onReset={handleReset} />
      )}
    </div>
  );
}

export default App;