import React, { useState } from 'react';

// O componente recebe uma função 'onUploadSuccess' do seu "pai" (App.jsx)
function UploadComponent({ onUploadSuccess }) {
  const [selectedFile, setSelectedFile] = useState(null);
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
    <div className="card">
      <h1>Análise Financeira LeadPym</h1>
      <p>Envie seu extrato em formato .xlsx para uma análise instantânea.</p>
      
      <select name="banco">
        <option value="bb_pf">Banco do Brasil (PF)</option>
      </select>
      
      <input type="file" onChange={handleFileChange} accept=".xlsx" />
      
      <button onClick={handleUpload} disabled={isLoading}>
        {isLoading ? 'Analisando...' : 'Analisar Agora'}
      </button>

      {error && <p style={{ color: 'red' }}>{error}</p>}
    </div>
  );
}

export default UploadComponent;