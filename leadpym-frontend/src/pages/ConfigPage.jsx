/* eslint-disable no-irregular-whitespace */
import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
// import MultiSelectComponent from '../components/MultiSelectComponent'; // (Removido na limpeza anterior)

function ConfigPage() {
  // --- Estados para a Gestão de Tipos de Categoria ---
  const [allCategoryTypes, setAllCategoryTypes] = useState([]); 
  const [pendingCategoryTypes, setPendingCategoryTypes] = useState([]); 
  const [isLoadingTypes, setIsLoadingTypes] = useState(true);
  const [errorTypes, setErrorTypes] = useState(null);
  const [successTypes, setSuccessTypes] = useState('');

  // --- Estados para a Seção 2: Metas (OKRs) ---
  const [metas, setMetas] = useState({
    entradasOperacionais: 0,
    geracaoCaixaOperacional: 0,
    custosFixos: 0,
    custosVariaveis: 0
  });
  const [period, setPeriod] = useState('this_month');
  const [isLoadingMetas, setIsLoadingMetas] = useState(true);
  const [errorMetas, setErrorMetas] = useState(null);
  const [successMetas, setSuccessMetas] = useState('');
  
  // --- [NOVO V5.5] Estados para a Seção 3: Orçamento ---
  const [orcamento, setOrcamento] = useState({
    entradasOperacionais: 0,
    custosFixos: 0,
    custosVariaveis: 0,
    custosPessoais: 0
  });
  const [isLoadingOrcamento, setIsLoadingOrcamento] = useState(true);
  const [errorOrcamento, setErrorOrcamento] = useState(null);
  const [successOrcamento, setSuccessOrcamento] = useState('');
  // --- [FIM DA MUDANÇA] ---
  
  
  // --- [ATUALIZADO V5.5] ---
  // useEffect agora busca TODOS os 3 dados
  useEffect(() => {
    const token = localStorage.getItem('authToken');
    setErrorTypes(null);
    setErrorMetas(null);
    setErrorOrcamento(null);

    // 1. Função para buscar os Tipos de Categoria
    const fetchCategoryTypes = async () => {
      setIsLoadingTypes(true);
      try {
        const typesResponse = await fetch('http://127.0.0.1:5000/api/category-types', {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!typesResponse.ok) throw new Error('Falha ao buscar tipos de categoria.');
        const typesData = await typesResponse.json();
        setAllCategoryTypes(typesData); 
        setPendingCategoryTypes(typesData.filter(cat => cat.type === 'NaoClassificado'));
      } catch (err) {
        setErrorTypes(err.message);
      } finally {
        setIsLoadingTypes(false);
      }
    };

    // 2. Função para buscar as Metas (baseado no período)
    const fetchMetas = async () => {
      setIsLoadingMetas(true);
      try {
        const metasResponse = await fetch(`http://127.0.0.1:5000/api/metas?period=${period}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!metasResponse.ok) throw new Error('Falha ao buscar metas salvas.');
        const metasData = await metasResponse.json();
        setMetas(() => ({
          entradasOperacionais: 0, geracaoCaixaOperacional: 0, custosFixos: 0, custosVariaveis: 0, 
          ...metasData  
        }));
      } catch (err) {
        setErrorMetas(err.message);
      } finally {
        setIsLoadingMetas(false);
      }
    };

    // 3. --- [NOVO V5.5] Função para buscar o Orçamento (baseado no período) ---
    const fetchOrcamento = async () => {
      setIsLoadingOrcamento(true);
      try {
        const orcamentoResponse = await fetch(`http://127.0.0.1:5000/api/orcamento?period=${period}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!orcamentoResponse.ok) throw new Error('Falha ao buscar orçamento salvo.');
        const orcamentoData = await orcamentoResponse.json();
        // Preenche o estado 'orcamento' com os dados do backend
        setOrcamento(() => ({
          entradasOperacionais: 0, custosFixos: 0, custosVariaveis: 0, custosPessoais: 0, 
          ...orcamentoData  
        }));
      } catch (err) {
        setErrorOrcamento(err.message);
      } finally {
        setIsLoadingOrcamento(false);
      }
    };
    // --- [FIM DA MUDANÇA] ---

    // Executa todas as buscas
    fetchCategoryTypes();
    fetchMetas();
    fetchOrcamento(); // <-- [NOVO V5.5]
    
  }, [period]); // Re-busca se o período mudar

  // --- Funções para a Gestão de Tipos de Categoria (Sem alterações) ---
  const handleTypeChange = (categoryName, newType) => {
    setAllCategoryTypes(prevTypes =>
      prevTypes.map(cat =>
        cat.category_name === categoryName
          ? { ...cat, type: newType }
          : cat
      )
    );
    setPendingCategoryTypes(prevTypes =>
      prevTypes.map(cat =>
        cat.category_name === categoryName
          ? { ...cat, type: newType }
          : cat
      )
    );
  };
  const handleSaveTypes = async () => {
    const token = localStorage.getItem('authToken');
    setErrorTypes(null);
    setSuccessTypes('');
    try {
      const response = await fetch('http://127.0.0.1:5000/api/save-category-types', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(allCategoryTypes) 
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.erro || 'Falha ao salvar os tipos de categoria.');
      }
      setSuccessTypes(data.msg);
      setPendingCategoryTypes(prevTypes => prevTypes.filter(cat => cat.type === 'NaoClassificado'));
    } catch (err) {
      setErrorTypes(err.message);
    } finally {
      setTimeout(() => setSuccessTypes(''), 3000);
    }
  };
  
  // --- Funções para a Seção 2: Metas (Sem alterações) ---
  const handleMetaChange = (kpiName, value) => {
    setMetas(prevMetas => ({
      ...prevMetas,
      [kpiName]: value
    }));
  };
  const handleSaveMetas = async () => {
    const token = localStorage.getItem('authToken');
    setErrorMetas(null);
    setSuccessMetas('');
    const metasParaSalvar = {
      entradasOperacionais: parseFloat(metas.entradasOperacionais) || 0,
      geracaoCaixaOperacional: parseFloat(metas.geracaoCaixaOperacional) || 0,
      custosFixos: parseFloat(metas.custosFixos) || 0,
      custosVariaveis: parseFloat(metas.custosVariaveis) || 0,
    };
    try {
      const response = await fetch('http://127.0.0.1:5000/api/metas', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          period: period,
          metas: metasParaSalvar
        })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.erro || 'Falha ao salvar metas.');
      setSuccessMetas(data.msg);
    } catch (err) {
      setErrorMetas(err.message);
    } finally {
      setTimeout(() => setSuccessMetas(''), 3000);
    }
  };
  
  // --- [NOVO V5.5] Funções para a Seção 3: Orçamento ---
  const handleOrcamentoChange = (itemName, value) => {
    setOrcamento(prevOrcamento => ({
      ...prevOrcamento,
      [itemName]: value
    }));
  };
  
  const handleSaveOrcamento = async () => {
    const token = localStorage.getItem('authToken');
    setErrorOrcamento(null);
    setSuccessOrcamento('');

    // Prepara os dados para enviar (garante que são números)
    const orcamentoParaSalvar = {
      entradasOperacionais: parseFloat(orcamento.entradasOperacionais) || 0,
      custosFixos: parseFloat(orcamento.custosFixos) || 0,
      custosVariaveis: parseFloat(orcamento.custosVariaveis) || 0,
      custosPessoais: parseFloat(orcamento.custosPessoais) || 0,
    };

    try {
      const response = await fetch('http://127.0.0.1:5000/api/orcamento', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          period: period,
          orcamento: orcamentoParaSalvar // A rota espera a chave 'orcamento'
        })
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.erro || 'Falha ao salvar orçamento.');
      }
      setSuccessOrcamento(data.msg);

    } catch (err) {
      setErrorOrcamento(err.message);
    } finally {
      setTimeout(() => setSuccessOrcamento(''), 3000);
    }
  };
  // --- [FIM DA MUDANÇA] ---

  
  // --- Estilos (Sem alterações) ---
  const infoBoxStyle = {
    padding: '1rem',
    margin: '1rem 0',
    fontSize: '0.9rem',
    borderRadius: '4px'
  };
  const darkInputStyle = {
    backgroundColor: '#2d2d2d', 
    color: '#EFEFEF', 
    border: '1px solid #555', 
    borderRadius: '8px', 
    padding: '0.75rem 1rem', 
    fontSize: '0.95rem', 
    width: 'auto', 
    minWidth: '190px' 
  };
  const darkInputStyleMetas = {
    ...darkInputStyle, 
    width: '100%', 
    boxSizing: 'border-box'
  };

  /**
   * Renderiza a Seção 1: Gestão de Tipos de Categoria
   */
  const renderCategoryTypeSection = () => {
    // (Sem alterações)
    if (isLoadingTypes) return <p>Carregando tipos de categoria...</p>;
    const hasPendingTypes = pendingCategoryTypes.length > 0;

    return (
      <div style={{ marginBottom: '2rem' }}>
        <h2>Gestão de Tipos de Categoria</h2>
        <div style={{...infoBoxStyle, backgroundColor: 'rgba(59, 130, 246, 0.1)', borderLeftColor: '#3B82F6'}}>
          <h4 style={{marginTop: 0}}>Passo Fundamental</h4>
          <p>
            Esta configuração pertence a uma versão anterior e ainda não altera os indicadores do painel atual. Antes, ela permitia
            definir tipos de categoria para outros indicadores.
          </p>
          <ul>
            <li><strong>Receita:</strong> Qualquer entrada de dinheiro (ex: "Vendas").</li>
            <li><strong>Custo Variável:</strong> Custos que aumentam se você vender mais (ex: "Fornecedores", "Impostos").</li>
            <li><strong>Custo Fixo:</strong> Custos que não mudam, vendendo ou não (ex: "Aluguel", "Folha").</li>
            <li><strong>Despesa Pessoal:</strong> Retiradas, gastos pessoais (ex: "Escola Filho", "iFood Fim de Semana").</li>
          </ul>
        </div>
        {errorTypes && <p style={{ color: 'red' }}>Erro: {errorTypes}</p>}
        {successTypes && <div className="success-message" style={{marginBottom: '1rem'}}>{successTypes}</div>}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', maxHeight: '300px', overflowY: 'auto', border: '1px solid var(--cor-borda)', padding: '1rem', borderRadius: '8px' }}>
          {!hasPendingTypes && (
            <div style={{textAlign: 'center', padding: '1rem', color: 'var(--cor-sucesso-verde)'}}>
              <h4 style={{marginTop: 0}}>Tudo Certo!</h4>
              <p style={{margin: 0}}>Todos os seus tipos de categoria estão configurados.</p>
            </div>
          )}
          {pendingCategoryTypes.map(cat => (
            <div key={cat.category_name} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--cor-borda-leve)', paddingBottom: '0.5rem' }}>
              <label htmlFor={`select-${cat.category_name}`} style={{fontWeight: 500}}>{cat.category_name}</label>
              <select 
                id={`select-${cat.category_name}`}
                value={cat.type}
                onChange={(e) => handleTypeChange(cat.category_name, e.target.value)}
                style={darkInputStyle} 
              >
                <option value="NaoClassificado">-- Selecione um Tipo --</option>
                <option value="Receita">Receita</option>
                <option value="Custo Fixo">Custo Fixo</option>
                <option value="Custo Variável">Custo Variável</option>
                <option value="Despesa Pessoal">Despesa Pessoal</option>
              </select>
            </div>
          ))}
        </div>
        {hasPendingTypes && (
          <button onClick={handleSaveTypes} style={{marginTop: '1rem', width: '100%'}}>
            Salvar Tipos de Categoria
          </button>
        )}
      </div>
    );
  };

  /**
   * Renderiza a Seção 2: Metas (OKRs)
   */
  const renderMetasSection = () => {
    // (Sem alterações)
    if (isLoadingMetas) return <p>Carregando metas...</p>;
    return (
      <div style={{ marginBottom: '2rem' }}>
        <h2>Definição de Metas (OKR)</h2>
        <div style={{...infoBoxStyle, backgroundColor: 'rgba(74, 222, 128, 0.1)', borderLeftColor: 'var(--cor-primaria-verde)'}}>
          <h4 style={{marginTop: 0}}>Defina seus Alvos</h4>
          <p>
            Defina suas metas financeiras (OKRs) para o período. O dashboard irá comparar seu resultado atual com estes alvos.
          </p>
        </div>
        {errorMetas && <p style={{ color: 'red' }}>Erro: {errorMetas}</p>}
        {successMetas && <div className="success-message" style={{marginBottom: '1rem'}}>{successMetas}</div>}
        <div style={{marginBottom: '1rem'}}>
          <label htmlFor="period-select" style={{marginRight: '10px'}}>Período da Meta:</label>
          <select 
            id="period-select" 
            value={period} 
            onChange={(e) => setPeriod(e.target.value)}
            style={darkInputStyle}
          >
            <option value="this_month">Este Mês</option>
            <option value="last_month">Mês Passado</option>
            <option value="last_90_days">Últimos 90 Dias</option>
          </select>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div>
            <label htmlFor="meta-entradasOperacionais" style={{display: 'block', marginBottom: '0.5rem'}}>Meta de Entradas Operacionais (R$)</label>
            <input 
              id="meta-entradasOperacionais" type="number" placeholder="Ex: 30000"
              value={metas.entradasOperacionais || ''}
              onChange={(e) => handleMetaChange('entradasOperacionais', e.target.value)}
              style={darkInputStyleMetas} 
            />
          </div>
          <div>
            <label htmlFor="meta-geracaoCaixaOperacional" style={{display: 'block', marginBottom: '0.5rem'}}>Meta de Geração de Caixa Operacional (R$)</label>
            <input 
              id="meta-geracaoCaixaOperacional" type="number" placeholder="Ex: 5000"
              value={metas.geracaoCaixaOperacional || ''}
              onChange={(e) => handleMetaChange('geracaoCaixaOperacional', e.target.value)}
              style={darkInputStyleMetas} 
            />
          </div>
          <div>
            <label htmlFor="meta-custosFixos" style={{display: 'block', marginBottom: '0.5rem'}}>Meta de Custos Fixos (R$)</label>
            <input 
              id="meta-custosFixos" type="number" placeholder="Ex: 10000"
              value={metas.custosFixos || ''}
              onChange={(e) => handleMetaChange('custosFixos', e.target.value)}
              style={darkInputStyleMetas} 
            />
          </div>
          <div>
            <label htmlFor="meta-custosVariaveis" style={{display: 'block', marginBottom: '0.5rem'}}>Meta de Custos Variáveis (R$)</label>
            <input 
              id="meta-custosVariaveis" type="number" placeholder="Ex: 15000"
              value={metas.custosVariaveis || ''}
              onChange={(e) => handleMetaChange('custosVariaveis', e.target.value)}
              style={darkInputStyleMetas} 
            />
          </div>
        </div>
        <button onClick={handleSaveMetas} style={{marginTop: '1.5rem', width: '100%'}}>
          Salvar Metas
        </button>
      </div>
    );
  };
  
  // --- [NOVO V5.5] Renderiza a Seção 3: Orçamento (Budget) ---
  const renderOrcamentoSection = () => {
    if (isLoadingOrcamento) return <p>Carregando orçamento...</p>;

    return (
      <div>
        <h2>Planejamento Orçamentário (Budget)</h2>
        <div style={{...infoBoxStyle, backgroundColor: 'rgba(239, 68, 68, 0.1)', borderLeftColor: 'var(--cor-erro-vermelho)'}}>
          <h4 style={{marginTop: 0}}>Defina seus Tetos de Gasto</h4>
          <p>
            Este é o seu "Plano de Voo" mensal. Defina o teto de gasto para cada conta. 
            O Relatório DRE irá comparar o **Orçado vs. Realizado**.
          </p>
        </div>

        {errorOrcamento && <p style={{ color: 'red' }}>Erro: {errorOrcamento}</p>}
        {successOrcamento && <div className="success-message" style={{marginBottom: '1rem'}}>{successOrcamento}</div>}
        
        {/* O seletor de período é o MESMO das Metas, então não precisamos repetir */}
        
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          
          <div>
            <label htmlFor="orc-entradasOperacionais" style={{display: 'block', marginBottom: '0.5rem'}}>Orçamento de Entradas Operacionais (R$)</label>
            <input 
              id="orc-entradasOperacionais"
              type="number"
              placeholder="Ex: 30000"
              value={orcamento.entradasOperacionais || ''}
              onChange={(e) => handleOrcamentoChange('entradasOperacionais', e.target.value)}
              style={darkInputStyleMetas}
            />
          </div>

          <div>
            <label htmlFor="orc-custosVariaveis" style={{display: 'block', marginBottom: '0.5rem'}}>Teto de Custos Variáveis (R$)</label>
            <input 
              id="orc-custosVariaveis"
              type="number"
              placeholder="Ex: 15000"
              value={orcamento.custosVariaveis || ''}
              onChange={(e) => handleOrcamentoChange('custosVariaveis', e.target.value)}
              style={darkInputStyleMetas}
            />
          </div>
          
          <div>
            <label htmlFor="orc-custosFixos" style={{display: 'block', marginBottom: '0.5rem'}}>Teto de Custos Fixos (R$)</label>
            <input 
              id="orc-custosFixos"
              type="number"
              placeholder="Ex: 10000"
              value={orcamento.custosFixos || ''}
              onChange={(e) => handleOrcamentoChange('custosFixos', e.target.value)}
              style={darkInputStyleMetas}
            />
          </div>

          <div>
            <label htmlFor="orc-custosPessoais" style={{display: 'block', marginBottom: '0.5rem'}}>Teto de Retiradas Pessoais (R$)</label>
            <input 
              id="orc-custosPessoais"
              type="number"
              placeholder="Ex: 4000"
              value={orcamento.custosPessoais || ''}
              onChange={(e) => handleOrcamentoChange('custosPessoais', e.target.value)}
              style={darkInputStyleMetas}
            />
          </div>

        </div>

        <button onClick={handleSaveOrcamento} style={{marginTop: '1.5rem', width: '100%'}}>
          Salvar Orçamento
        </button>
      </div>
    );
  };
  // --- [FIM DA MUDANÇA] ---


  // --- RENDER PRINCIPAL ATUALIZADO ---
  return (
    <div className="card" style={{ width: '80%', maxWidth: '800px' }}>
      <Link 
        to="/app" 
        style={{ 
          alignSelf: 'flex-start', 
          marginBottom: '1rem', 
          textDecoration: 'none', 
          color: 'var(--cor-primaria-verde)',
          fontWeight: '500' 
        }}>
        ← Voltar para o Início
      </Link>
      
      {/* SEÇÃO 1: TIPOS DE CATEGORIA */}
      {renderCategoryTypeSection()}
      
      <hr style={{margin: '2rem 0', border: 'none', borderBottom: '1px solid var(--cor-borda)'}} />

      {/* SEÇÃO 2: METAS (OKRs) */}
      {renderMetasSection()}

      {/* --- [NOVO V5.5] SEÇÃO 3: ORÇAMENTO --- */}
      <hr style={{margin: '2rem 0', border: 'none', borderBottom: '1px solid var(--cor-borda)'}} />
      {renderOrcamentoSection()}
      {/* --- [FIM DA MUDANÇA] --- */}

    </div>
  );
}

export default ConfigPage;