import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';

function UploadComponent({ onUploadSuccess, onError }) {
  // MUDANÇA 1: O estado agora guarda uma LISTA de arquivos, não um só.
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [resultado, setResultado] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [accountId, setAccountId] = useState('');
  const [accountName, setAccountName] = useState('');
  const [openingDate, setOpeningDate] = useState('');
  const [openingBalance, setOpeningBalance] = useState('');

  useEffect(() => {
    const token = localStorage.getItem('authToken');
    fetch('http://127.0.0.1:5000/api/accounts', { headers: { Authorization: 'Bearer ' + token } })
      .then(async response => { if (!response.ok) throw new Error('Não foi possível carregar as contas.'); return response.json(); })
      .then(setAccounts).catch(err => onError(err.message));
  }, []);

  const createAccount = async () => {
    try {
      const response = await fetch('http://127.0.0.1:5000/api/accounts', {
        method: 'POST', headers: { Authorization: 'Bearer ' + localStorage.getItem('authToken'), 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: accountName })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.erro || 'Não foi possível criar a conta.');
      setAccounts(previous => [...previous, data]); setAccountId(String(data.id)); setAccountName('');
    } catch (err) { onError(err.message); }
  }; 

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
    setResultado(null);
    onError(null); 
  };

  // Em: src/components/UploadComponent.jsx

  const handleUpload = async () => {
    if (!accountId) {
      onError("Selecione ou crie uma conta.");
      return;
    }
    if (selectedFiles.length !== 1) {
      onError("Selecione um extrato por vez.");
      return;
    }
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
    formData.append('account_id', accountId);
    formData.append('opening_date', openingDate);
    formData.append('opening_balance', openingBalance);

    
    selectedFiles.forEach(file => {
      formData.append('extratos[]', file);
    });
    
    try {
      const response = await fetch('http://127.0.0.1:5000/upload', {
        method: 'POST',
        headers: headers,
        body: formData,
      });
      const data = await response.json().catch(() => ({}));
      setResultado(data);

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
  const renderFileNames = () => selectedFiles.length ? selectedFiles[0].name : 'Nenhum arquivo escolhido';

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
          Faça o upload de um extrato por vez (.xlsx ou .csv)
        </h2>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1.5rem', width: '80%' }}>
        
        <label>Conta
          <select value={accountId} onChange={event => setAccountId(event.target.value)}>
            <option value="">Selecione uma conta</option>
            {accounts.map(account => <option key={account.id} value={account.id}>{account.name}</option>)}
          </select>
        </label>
        <div><label>Nova conta <input value={accountName} onChange={event => setAccountName(event.target.value)} maxLength={120} /></label>
          <button type="button" disabled={!accountName.trim()} onClick={createAccount}>Criar conta</button>
        </div>
        <p>Opcional: informe o saldo imediatamente antes dos lançamentos na data indicada.</p>
        <label>Data inicial <input type="date" value={openingDate} onChange={event => setOpeningDate(event.target.value)} /></label>
        <label>Saldo inicial (R$) <input type="number" step="0.01" value={openingBalance} onChange={event => setOpeningBalance(event.target.value)} /></label>
        {resultado && <div role="status" style={{ textAlign: 'left', width: '100%' }}>
          {resultado.msg && <p>{resultado.msg}</p>}
          {resultado.avisos?.length > 0 && <ul>{resultado.avisos.map((aviso, index) => <li key={index}>{aviso}</li>)}</ul>}
          {resultado.descartadas_duplicadas > 0 && <p>{resultado.descartadas_duplicadas} lançamento(s) com data, descrição e valor iguais foram ignorados como possíveis duplicatas. Confira se eram transações distintas.</p>}
          {resultado.msg && <Link to="/app/dashboard">Ver dashboard</Link>}
        </div>}

        {/* MUDANÇA 6: Adicionamos o atributo 'multiple' ao input */}
        <input 
          type="file" 
          id="file-upload" 
          onChange={handleFileChange} 
          accept=".xlsx,.csv"
          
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