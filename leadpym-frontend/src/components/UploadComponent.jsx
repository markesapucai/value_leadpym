import React, { useState } from 'react';

// O componente recebe uma função 'onUploadSuccess' do seu "pai" (App.jsx)
function UploadComponent({ onUploadSuccess }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [planilhaTipo, setPlanilhaTipo] = useState('bb_pf'); // Valor inicial
  const [isLoading, setIsLoading] = useState(false);
  const [saldoInicial, setSaldoInicial] = useState('0');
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
    formData.append('saldo_inicial', saldoInicial);

    try {
      // A MÁGICA ACONTECE AQUI: A chamada para o seu backend Flask!
      const response = await fetch('https://value-leadpym.onrender.com/upload', {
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
    <div 
      className="card" 
      style={{
        minWidth: '500px', 
        maxWidth: '600px', // Limitando a largura do card para melhor visual
        textAlign: 'center',
        display: 'flex', 
        flexDirection: 'column', 
        alignItems: 'center', // Centraliza itens horizontalmente
        padding: '2rem' // Mais padding interno para o card
      }}
    >
      
      {/* Logo e Slogan: Espaçamento e Fonte Ajustados */}
      <div style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
        <img src="/logo.png" alt="Leadpym Logo" style={{ height: '60px', marginBottom: '0.8rem' }} />
        <h2 style={{margin: '0', color: 'var(--cor-texto-claro)', fontWeight: '300', fontSize: '1rem'}}>
          Inteligência Financeira para o seu Negócio
        </h2>
      </div>

      {/* Conteúdo Principal do Formulário: Centralizado e com Espaçamento Consistente */}
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1.5rem', width: '80%' }}>
        
        {/* Tipo de Planilha (Select) */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', width: '100%' }}>
          <label htmlFor="tipoPlanilha" style={{color: 'var(--cor-texto-claro)', fontSize: '1.1rem', whiteSpace: 'nowrap'}}>Tipo de Planilha:</label>
          <select 
            id="tipoPlanilha" 
            value={planilhaTipo} 
            onChange={(e) => setPlanilhaTipo(e.target.value)}
            style={{
              padding: '0.6rem 1rem',
              borderRadius: '8px',
              border: '1px solid var(--cor-borda)',
              backgroundColor: 'rgba(255, 255, 255, 0.1)',
              color: 'var(--cor-texto-claro)',
              fontSize: '1.1rem', // Padronizado com o label
              width: 'auto' // Largura automática para o select
            }}
          >
            <option value="bb_pf">Banco do Brasil (PF)</option>
            <option value="sorveteria">Minha Sorveteria (Personalizado)</option>
          </select>
        </div>

        {/* Saldo Inicial (Input) */}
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
              fontSize: '1.1rem', // Padronizado com o label
              textAlign: 'right', // Alinha o texto à direita
              width: '120px' // Largura fixa para o input de número
            }}
          />
        </div>

        {/* Botão de Escolher Arquivo Estilizado */}
        <input 
          type="file" 
          id="file-upload" 
          onChange={handleFileChange} 
          accept=".xlsx,.csv"
          style={{ display: 'none' }} // Esconde o input feio com estilo inline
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
              whiteSpace: 'nowrap' // Evita que o texto quebre
            }}
          >
            Escolher Arquivo
          </label>
          <span style={{ fontSize: '0.9em', color: 'var(--cor-texto-claro)', flex: 1, textAlign: 'left' }}>
            {selectedFile ? selectedFile.name : 'Nenhum arquivo escolhido'}
          </span>
        </div>
        
        {/* Botão Analisar Agora: Centralizado e com largura total */}
        <button 
          onClick={handleUpload} 
          disabled={isLoading} 
          style={{width: '100%', padding: '0.8em 1.2em', fontSize: '1.1rem', marginTop: '1rem'}}
        >
          {isLoading ? 'Analisando...' : 'Analisar Agora'}
        </button>

        {/* Mensagens de Erro */}
        {error && <p style={{ color: '#FF5733', fontSize: '0.9rem', marginTop: '1rem' }}>{error}</p>}

      </div>
    </div>
  );
}

export default UploadComponent;