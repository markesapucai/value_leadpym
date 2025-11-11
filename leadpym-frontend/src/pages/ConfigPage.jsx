/* eslint-disable no-irregular-whitespace */
import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
// import MultiSelectComponent from '../components/MultiSelectComponent'; // (Removido na limpeza anterior)

function ConfigPage() {
  // --- Estados para a Gestão de Tipos de Categoria ---
  const [allCategoryTypes, setAllCategoryTypes] = useState([]); // Armazena TODOS os tipos
  const [pendingCategoryTypes, setPendingCategoryTypes] = useState([]); // Armazena SÓ OS PENDENTES
  const [isLoadingTypes, setIsLoadingTypes] = useState(true);
  const [errorTypes, setErrorTypes] = useState(null);
  const [successTypes, setSuccessTypes] = useState('');

  // --- [NOVO V4.0] Estados para a Seção 2: Metas (OKRs) ---
  const [metas, setMetas] = useState({
    receitaTotal: 0,
    lucroOperacional: 0,
    custosFixos: 0,
    custosVariaveis: 0
  });
  const [period, setPeriod] = useState('this_month');
  const [isLoadingMetas, setIsLoadingMetas] = useState(true);
  const [errorMetas, setErrorMetas] = useState(null);
  const [successMetas, setSuccessMetas] = useState('');
  
  
  // --- [ATUALIZADO V5.3] ---
  // useEffect agora busca AMBOS os dados (Tipos e Metas)
  useEffect(() => {
    const token = localStorage.getItem('authToken');

    // Função para buscar os Tipos de Categoria
    const fetchCategoryTypes = async () => {
      setErrorTypes(null);
      setIsLoadingTypes(true);
      try {
        const typesResponse = await fetch('http://127.0.0.1:5000/api/category-types', {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!typesResponse.ok) {
          throw new Error('Falha ao buscar dados dos tipos de categoria.');
        }
        const typesData = await typesResponse.json();
        setAllCategoryTypes(typesData); // Armazena a lista completa
        
        // --- [MUDANÇA PEDIDO 2] ---
        // Filtra para mostrar apenas os pendentes
        setPendingCategoryTypes(typesData.filter(cat => cat.type === 'NaoClassificado'));
        // --- [FIM DA MUDANÇA] ---

      } catch (err) {
        setErrorTypes(err.message);
      } finally {
        setIsLoadingTypes(false);
      }
    };

    // Função para buscar as Metas (baseado no período)
    const fetchMetas = async () => {
      setErrorMetas(null);
      setIsLoadingMetas(true);
      try {
        const metasResponse = await fetch(`http://127.0.0.1:5000/api/metas?period=${period}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!metasResponse.ok) {
          throw new Error('Falha ao buscar metas salvas.');
        }
        const metasData = await metasResponse.json();
        // Preenche o estado 'metas' com os dados do backend
        setMetas(prevMetas => ({
          ...prevMetas, // Mantém os padrões (0)
          ...metasData  // Sobrescreve com o que veio do DB
        }));
      } catch (err) {
        setErrorMetas(err.message);
      } finally {
        setIsLoadingMetas(false);
      }
    };

    fetchCategoryTypes();
    fetchMetas();
  }, [period]); // Re-busca as metas se o período mudar

  // --- Funções para a Gestão de Tipos de Categoria ---

  /**
   * Atualiza o 'tipo' de uma categoria no estado local.
   * IMPORTANTE: Agora ele atualiza as DUAS listas (a completa e a pendente)
   */
  const handleTypeChange = (categoryName, newType) => {
    // Atualiza a lista completa (que será enviada ao backend)
    setAllCategoryTypes(prevTypes =>
      prevTypes.map(cat =>
        cat.category_name === categoryName
          ? { ...cat, type: newType }
          : cat
      )
    );
    
    // Atualiza a lista pendente (que o usuário vê)
    setPendingCategoryTypes(prevTypes =>
      prevTypes.map(cat =>
        cat.category_name === categoryName
          ? { ...cat, type: newType }
          : cat
      )
    );
  };

  /**
   * Salva TODOS os tipos de categoria no backend.
   */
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
        // Envia a lista COMPLETA, não apenas a pendente
        body: JSON.stringify(allCategoryTypes) 
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.erro || 'Falha ao salvar os tipos de categoria.');
      }
      setSuccessTypes(data.msg);

      // --- [MUDANÇA PEDIDO 2] ---
      // Após salvar, remove os itens configurados da lista de pendentes
      setPendingCategoryTypes(prevTypes => prevTypes.filter(cat => cat.type === 'NaoClassificado'));
      // --- [FIM DA MUDANÇA] ---

    } catch (err) {
      setErrorTypes(err.message);
    } finally {
      setTimeout(() => setSuccessTypes(''), 3000);
    }
  };

  // --- [NOVO V4.0] Funções para a Seção 2: Metas ---

  /**
   * Atualiza o valor de uma meta no estado local
   */
  const handleMetaChange = (kpiName, value) => {
    setMetas(prevMetas => ({
      ...prevMetas,
      [kpiName]: value
    }));
  };

  /**
   * Salva o objeto de metas no backend
   */
  const handleSaveMetas = async () => {
    const token = localStorage.getItem('authToken');
    setErrorMetas(null);
    setSuccessMetas('');

    // Prepara os dados para enviar (garante que são números)
    const metasParaSalvar = {
      receitaTotal: parseFloat(metas.receitaTotal) || 0,
      lucroOperacional: parseFloat(metas.lucroOperacional) || 0,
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
      if (!response.ok) {
        throw new Error(data.erro || 'Falha ao salvar metas.');
      }
      setSuccessMetas(data.msg);

    } catch (err) {
      setErrorMetas(err.message);
    } finally {
      setTimeout(() => setSuccessMetas(''), 3000);
    }
  };

  
  // --- [ATUALIZADO V5.3] Estilos dos inputs/selects ---
  const infoBoxStyle = {
    padding: '1rem',
    margin: '1rem 0',
    fontSize: '0.9rem',
    borderRadius: '4px'
  };

  // Estilo para os selects e inputs (Pedido 3)
  const darkInputStyle = {
    backgroundColor: '#333', // Fundo escuro
    color: '#fff', // Texto branco
    border: '1px solid #555', // Borda sutil
    borderRadius: '4px',
    padding: '0.5rem',
    width: '180px' // Largura fixa para alinhar
  };
  
  const darkInputStyleMetas = {
    ...darkInputStyle,
    width: '100%', // Metas ocupam a largura toda
    boxSizing: 'border-box' // Garante que o padding não estoure
  };
  // --- [FIM DA MUDANÇA] ---


  /**
   * Renderiza a Seção 1: Gestão de Tipos de Categoria
   */
  const renderCategoryTypeSection = () => {
    if (isLoadingTypes) return <p>Carregando tipos de categoria...</p>;
    
    // --- [MUDANÇA PEDIDO 2] ---
    // Verifica se a lista de PENDENTES está vazia
    const hasPendingTypes = pendingCategoryTypes.length > 0;
    // --- [FIM DA MUDANÇA] ---

    return (
      <div style={{ marginBottom: '2rem' }}>
        <h2>Gestão de Tipos de Categoria</h2>
        <div style={{...infoBoxStyle, backgroundColor: 'rgba(59, 130, 246, 0.1)', borderLeftColor: '#3B82F6'}}>
          <h4 style={{marginTop: 0}}>Passo Fundamental</h4>
          <p>
            Defina a "natureza" de cada categoria. Isso é essencial para que o sistema
            calcule seu <strong>Ponto de Equilíbrio</strong> e <strong>Lucro Operacional</strong>.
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
          
          {/* --- [MUDANÇA PEDIDO 2] --- */}
          {!hasPendingTypes && (
            <div style={{textAlign: 'center', padding: '1rem', color: 'var(--cor-sucesso-verde)'}}>
              <h4 style={{marginTop: 0}}>Tudo Certo!</h4>
              <p style={{margin: 0}}>Todos os seus tipos de categoria estão configurados.</p>
            </div>
          )}
          
          {/* Mapeia apenas os tipos PENDENTES */}
          {pendingCategoryTypes.map(cat => (
            <div key={cat.category_name} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--cor-borda-leve)', paddingBottom: '0.5rem' }}>
              <label htmlFor={`select-${cat.category_name}`} style={{fontWeight: 500}}>{cat.category_name}</label>
              <select 
                id={`select-${cat.category_name}`}
                value={cat.type}
                onChange={(e) => handleTypeChange(cat.category_name, e.target.value)}
                style={darkInputStyle} // <-- [MUDANÇA PEDIDO 3]
              >
                <option value="NaoClassificado">-- Selecione um Tipo --</option>
                <option value="Receita">Receita</option>
                <option value="Custo Fixo">Custo Fixo</option>
                <option value="Custo Variável">Custo Variável</option>
                <option value="Despesa Pessoal">Despesa Pessoal</option>
              </select>
            </div>
          ))}
          {/* --- [FIM DA MUDANÇA] --- */}
        </div>
        
        {/* Só mostra o botão de salvar se tiver itens pendentes */}
        {hasPendingTypes && (
          <button onClick={handleSaveTypes} style={{marginTop: '1rem', width: '100%'}}>
            Salvar Tipos de Categoria
          </button>
        )}
      </div>
    );
  };

  /**
   * [NOVO V4.0] Renderiza a Seção 2: Metas (OKRs)
   */
  const renderMetasSection = () => {
    if (isLoadingMetas) return <p>Carregando metas...</p>;

    return (
      <div>
        <h2>Definição de Metas (OKR)</h2>
        <div style={{...infoBoxStyle, backgroundColor: 'rgba(74, 222, 128, 0.1)', borderLeftColor: 'var(--cor-primaria-verde)'}}>
          <h4 style={{marginTop: 0}}>Defina seus Alvos</h4>
          <p>
            Defina suas metas financeiras para o período selecionado. O dashboard irá comparar seu resultado atual com estes alvos.
          </p>
        </div>

        {errorMetas && <p style={{ color: 'red' }}>Erro: {errorMetas}</p>}
        {successMetas && <div className="success-message" style={{marginBottom: '1rem'}}>{successMetas}</div>}

        {/* Seletor de Período para as Metas */}
        <div style={{marginBottom: '1rem'}}>
          <label htmlFor="period-select" style={{marginRight: '10px'}}>Período da Meta:</label>
          <select 
            id="period-select" 
            value={period} 
            onChange={(e) => setPeriod(e.target.value)}
            style={darkInputStyle} // <-- [MUDANÇA PEDIDO 3]
          >
            <option value="this_month">Este Mês</option>
            <option value="last_month">Mês Passado</option>
            <option value="last_90_days">Últimos 90 Dias</option>
          </select>
        </div>

        {/* Inputs das Metas */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          
          {/* Meta de Receita Total */}
          <div>
            <label htmlFor="meta-receitaTotal" style={{display: 'block', marginBottom: '0.5rem'}}>Meta de Receita Total (R$)</label>
            <input 
              id="meta-receitaTotal"
              type="number"
              placeholder="Ex: 30000"
              value={metas.receitaTotal || ''}
              onChange={(e) => handleMetaChange('receitaTotal', e.target.value)}
              style={darkInputStyleMetas} // <-- [MUDANÇA PEDIDO 3]
            />
          </div>

          {/* Meta de Lucro Operacional */}
          <div>
            <label htmlFor="meta-lucroOperacional" style={{display: 'block', marginBottom: '0.5rem'}}>Meta de Lucro Operacional (R$)</label>
            <input 
              id="meta-lucroOperacional"
              type="number"
              placeholder="Ex: 5000"
              value={metas.lucroOperacional || ''}
              onChange={(e) => handleMetaChange('lucroOperacional', e.target.value)}
              style={darkInputStyleMetas} // <-- [MUDANÇA PEDIDO 3]
            />
          </div>

          {/* Meta de Custos Fixos */}
          <div>
            <label htmlFor="meta-custosFixos" style={{display: 'block', marginBottom: '0.5rem'}}>Meta de Custos Fixos (R$)</label>
            <input 
              id="meta-custosFixos"
              type="number"
              placeholder="Ex: 10000"
              value={metas.custosFixos || ''}
              onChange={(e) => handleMetaChange('custosFixos', e.target.value)}
              style={darkInputStyleMetas} // <-- [MUDANÇA PEDIDO 3]
            />
          </div>

          {/* Meta de Custos Variáveis */}
          <div>
            <label htmlFor="meta-custosVariaveis" style={{display: 'block', marginBottom: '0.5rem'}}>Meta de Custos Variáveis (R$)</label>
            <input 
              id="meta-custosVariaveis"
              type="number"
              placeholder="Ex: 15000"
              value={metas.custosVariaveis || ''}
              onChange={(e) => handleMetaChange('custosVariaveis', e.target.value)}
              style={darkInputStyleMetas} // <-- [MUDANÇA PEDIDO 3]
            />
          </div>

        </div>

        <button onClick={handleSaveMetas} style={{marginTop: '1.5rem', width: '100%'}}>
          Salvar Metas
        </button>

      </div>
    );
  };

  // --- RENDER PRINCIPAL ATUALIZADO ---
  return (
    <div className="card" style={{ width: '80%', maxWidth: '800px' }}>
      
      {/* --- [MUDANÇA PEDIDO 1] --- */}
      <Link 
        to="/app" 
        style={{ 
          alignSelf: 'flex-start', 
          marginBottom: '1rem', 
          textDecoration: 'none', 
          color: 'var(--cor-primaria-verde)', // Cor verde
          fontWeight: '500' 
        }}>
        ← Voltar para o Início
      </Link>
      {/* --- [FIM DA MUDANÇA] --- */}
      
      {/* SEÇÃO 1: TIPOS DE CATEGORIA */}
      {renderCategoryTypeSection()}
      
      <hr style={{margin: '2rem 0', border: 'none', borderBottom: '1px solid var(--cor-borda)'}} />

      {/* SEÇÃO 2: METAS (OKRs) */}
      {renderMetasSection()}

    </div>
  );
}

export default ConfigPage;