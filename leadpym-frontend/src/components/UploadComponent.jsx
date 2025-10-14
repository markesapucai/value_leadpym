import React, { useState, useEffect } from 'react';

function UploadComponent({ onUploadSuccess, onError }) {
  // MUDANÇA 1: O estado agora guarda uma LISTA de arquivos, não um só.
  const [selectedFiles, setSelectedFiles] = useState([]); 
  const [saldoInicial, setSaldoInicial] = useState('0');
  const [isLoading, setIsLoading] = useState(false);
  const [timer, setTimer] = useState(0);
  

  useEffect(() => {
    let intervalId;
    if (isLoading) {
      intervalId = setInterval(() => {
        setTimer(prevTimer => prevTimer + 1);
      }, 1000);
    } else {
      setTimer(0);
    }
    return () => clearInterval(intervalId);
  }, [isLoading]);

  // MUDANÇA 2: A função agora lida com múltiplos arquivos selecionados.
  const handleFileChange = (event) => {
    // event.target.files é uma lista, então convertemos para um array e guardamos no estado.
    setSelectedFiles(Array.from(event.target.files));
    onError(null); 
  };

  // Em: src/components/UploadComponent.jsx

  const handleUpload = async () => {
    if (selectedFiles.length === 0) {
      onError("Por favor, selecione um ou mais arquivos.");
      return;
    }
    setIsLoading(true);
    onError(null);

    const token = localStorage.getItem('authToken');
    if (!token) {
        onError("Sessão inválida. O token não foi encontrado. Faça login novamente.");
        setIsLoading(false);
        return;
    }

    const headers = new Headers();
    headers.append('Authorization', `Bearer ${token}`);
    
    const formData = new FormData();
    formData.append('saldo_inicial', saldoInicial);
    
    selectedFiles.forEach(file => {
      formData.append('extratos[]', file);
    });
    
    try {
      const response = await fetch('http://127.0.0.1:5000/upload', {
        method: 'POST',
        headers: headers,
        body: formData,
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.erro || data.msg || `Falha na requisição com status ${response.status}`);
      }
      
      onUploadSuccess(data);
    } catch (err) {
      onError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  // MUDANÇA 5: Lógica para mostrar o nome dos arquivos selecionados.
  const renderFileNames = () => {
    if (selectedFiles.length === 0) {
      return 'Nenhum arquivo escolhido';
    }
    if (selectedFiles.length === 1) {
      return selectedFiles[0].name;
    }
    return `${selectedFiles.length} arquivos selecionados`;
  };

  return (
    <div 
      className="card" 
      style={{
        minWidth: '500px', 
        maxWidth: '600px',
        textAlign: 'center',
        display: 'flex', 
        flexDirection: 'column', 
        alignItems: 'center',
        padding: '2rem'
      }}
    >
      
      <div style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
        <img src="/logo.png" alt="Leadpym Logo" style={{ height: '60px', marginBottom: '0.8rem' }} />
        <h2 style={{margin: '0', color: 'var(--cor-texto-claro)', fontWeight: '300', fontSize: '1rem'}}>
          Faça o upload de um ou mais extratos (.xlsx ou .csv)
        </h2>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1.5rem', width: '80%' }}>
        
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', width: '100%' }}>
          <label htmlFor="saldoInicial" style={{color: 'var(--cor-texto-claro)', fontSize: '1.1rem', whiteSpace: 'nowrap'}}>Saldo Inicial (R$):</label>
          <input
            id="saldoInicial"
            type="text" 
            value={saldoInicial}
            onChange={(e) => setSaldoInicial(e.target.value)}
            placeholder="Ex: 1500,50"
            style={{
              padding: '0.6rem 1rem',
              borderRadius: '8px',
              border: '1px solid var(--cor-borda)',
              backgroundColor: 'rgba(255, 255, 255, 0.1)',
              color: 'var(--cor-texto-claro)',
              fontSize: '1.1rem',
              textAlign: 'right',
              width: '120px'
            }}
          />
        </div>

        {/* MUDANÇA 6: Adicionamos o atributo 'multiple' ao input */}
        <input 
          type="file" 
          id="file-upload" 
          onChange={handleFileChange} 
          accept=".xlsx,.csv"
          multiple 
          style={{ display: 'none' }}
        />
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', width: '100%', marginBottom: '0.5rem' }}>
          <label 
            htmlFor="file-upload" 
            style={{
              borderRadius: '8px',
              border: '1px solid var(--cor-primaria-verde)',
              padding: '0.6em 1.2em',
              fontSize: '1em',
              fontWeight: '500',
              fontFamily: 'inherit',
              backgroundColor: 'transparent',
              color: 'var(--cor-primaria-verde)',
              cursor: 'pointer',
              transition: 'all 0.25s',
              display: 'inline-block',
              whiteSpace: 'nowrap'
            }}
          >
            Escolher Arquivos
          </label>
          <span style={{ fontSize: '0.9em', color: 'var(--cor-texto-claro)', flex: 1, textAlign: 'left', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {/* Usamos nossa nova função para exibir os nomes */}
            {renderFileNames()}
          </span>
        </div>
        
        <button 
          onClick={handleUpload} 
          disabled={isLoading || selectedFiles.length === 0} 
          style={{width: '100%', padding: '0.8em 1.2em', fontSize: '1.1rem', marginTop: '1rem'}}
        >
          {isLoading 
            ? `Analisando... (${timer}s / ~45s)` 
            : 'Analisar Agora'}
        </button>

      </div>
    </div>
  );
}

export default UploadComponent;