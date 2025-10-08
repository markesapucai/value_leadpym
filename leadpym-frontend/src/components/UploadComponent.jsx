import React, { useState } from 'react';

// O componente recebe uma função 'onUploadSuccess' do seu "pai" (App.jsx)
function UploadComponent({ onUploadSuccess }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [planilhaTipo, setPlanilhaTipo] = useState('bb_pf'); // Valor inicial
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const handleFileChange = (event) => {
    setSelectedFile(event.target.files[0]);
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setError('Por favor, selecione um arquivo.');
      return;
    }

    setIsLoading(true);
    setError('');

    // FormData é a forma padrão de enviar arquivos em requisições web
    const formData = new FormData();
    formData.append('extrato', selectedFile);
    formData.append('tipo_planilha', planilhaTipo);

    try {
      // A MÁGICA ACONTECE AQUI: A chamada para o seu backend Flask!
      const response = await fetch('http://127.0.0.1:5000/upload', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Falha no envio. O servidor respondeu com um erro.');
      }

      const data = await response.json();
      onUploadSuccess(data); // Chama a função do "pai" com os dados recebidos

    } catch (err) {
      setError(err.message || 'Ocorreu um erro ao processar o arquivo.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="card" style={{minWidth: '500px', textAlign: 'center'}}>
      <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
      <img src="/logo.png" alt="Leadpym Logo" style={{ height: '60px', marginBottom: '0.5rem' }} />
      <h2 style={{margin: '0', color: 'var(--cor-texto-claro)', fontWeight: '300', fontSize: '1.2rem'}}>Inteligência Financeira para o seu Negócio</h2>
    </div>
      
      {/* O select agora tem um valor e uma função onChange */}
      <select value={planilhaTipo} onChange={(e) => setPlanilhaTipo(e.target.value)}>
        <option value="bb_pf">Banco do Brasil (PF)</option>
        <option value="sorveteria">Minha Sorveteria (Personalizado)</option>
      </select>
      
      <input type="file" onChange={handleFileChange} accept=".xlsx,.csv" />
      
      <button onClick={handleUpload} disabled={isLoading}>
        {isLoading ? 'Analisando...' : 'Analisar Agora'}
      </button>

      {error && <p style={{ color: 'red' }}>{error}</p>}
    </div>
  );
}

export default UploadComponent;