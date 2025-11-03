/* eslint-disable no-irregular-whitespace */
import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';

function ConfigPage() {
  // --- Seção 1: Estados para Tipos de Categoria ---
  const [categoryTypes, setCategoryTypes] = useState([]);
  const [isLoadingTypes, setIsLoadingTypes] = useState(true);
  const [errorTypes, setErrorTypes] = useState(null);
  const [successTypes, setSuccessTypes] = useState('');

  // --- [NOVO V4.0] Estados para a Seção 2: Metas (OKR) ---
  const [period, setPeriod] = useState('this_month'); // O período que estamos editando
  const [metas, setMetas] = useState({
    receitaTotal: '',
    lucroLiquido: '',
    custosFixos: '',
    custosVariaveis: ''
  });
  const [isLoadingMetas, setIsLoadingMetas] = useState(true);
  const [errorMetas, setErrorMetas] = useState(null);
  const [successMetas, setSuccessMetas] = useState('');
  // --- [FIM DO NOVO BLOCO] ---

  
  // --- [useEffect ATUALIZADO V4.0] ---
  // Agora busca os dados das duas seções
  useEffect(() => {
    const token = localStorage.getItem('authToken');

    // Função para buscar os Tipos de Categoria (Seção 1)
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
        setCategoryTypes(typesData);
      } catch (err) {
        setErrorTypes(err.message);
      } finally {
        setIsLoadingTypes(false);
      }
    };

    // --- [NOVO V4.0] Função para buscar as Metas (Seção 2) ---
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
        // Preenche o estado 'metas' com os valores do banco (ou string vazia se não existir)
        setMetas({
          receitaTotal: metasData.receitaTotal || '',
          lucroLiquido: metasData.lucroLiquido || '',
          custosFixos: metasData.custosFixos || '',
          custosVariaveis: metasData.custosVariaveis || ''
        });
      } catch (err) {
        setErrorMetas(err.message);
      } finally {
        setIsLoadingMetas(false);
      }
    };
    // --- [FIM DO NOVO BLOCO] ---

    fetchCategoryTypes();
    fetchMetas();
    
    // O useEffect agora depende do 'period'
    // Se o usuário mudar o <select> de 'this_month' para 'last_month',
    // ele busca as metas daquele período.
  }, [period]); 
  // --- [FIM DA ATUALIZAÇÃO] ---

  // --- Funções para a Seção 1 (Tipos de Categoria) ---
  const handleTypeChange = (categoryName, newType) => {
    setCategoryTypes(prevTypes =>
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
        body: JSON.stringify(categoryTypes)
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.erro || 'Falha ao salvar os tipos de categoria.');
      }
      setSuccessTypes(data.msg);
    } catch (err) {
      setErrorTypes(err.message);
    } finally {
      setTimeout(() => setSuccessTypes(''), 3000);
    }
  };
  
  // --- [NOVAS FUNÇÕES V4.0] Funções para a Seção 2 (Metas) ---
  
  /**
   * Atualiza o estado 'metas' conforme o usuário digita nos inputs.
   */
  const handleMetaChange = (e) => {
    const { name, value } = e.target;
    setMetas(prevMetas => ({
      ...prevMetas,
      [name]: value
    }));
  };

  /**
   * Salva o objeto 'metas' no backend.
   */
  const handleSaveMetas = async () => {
    const token = localStorage.getItem('authToken');
    setErrorMetas(null);
    setSuccessMetas('');

    // Prepara os dados para enviar (garante que valores vazios não quebrem o backend)
    const metasParaSalvar = {
      receitaTotal: metas.receitaTotal || null,
      lucroLiquido: metas.lucroLiquido || null,
      custosFixos: metas.custosFixos || null,
      custosVariaveis: metas.custosVariaveis || null,
    };

    try {
      const response = await fetch('http://127.0.0.1:5000/api/metas', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        // Envia o período e o objeto de metas
        body: JSON.stringify({ 
          period: period,
          metas: metasParaSalvar
        })
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.erro || 'Falha ao salvar as metas.');
      }
      setSuccessMetas(data.msg);
    } catch (err) {
      setErrorMetas(err.message);
    } finally {
      setTimeout(() => setSuccessMetas(''), 3000);
    }
  };
  // --- [FIM DO NOVO BLOCO] ---


  /**
   * Renderiza a Seção 1: Gestão de Tipos de Categoria
   */
  const renderCategoryTypeSection = () => {
    if (isLoadingTypes) return <p>Carregando tipos de categoria...</p>;
    
    return (
      <div style={{ marginBottom: '2rem' }}>
        <h2>1. Gestão de Tipos de Categoria</h2>
        <div style={{...infoBoxStyle, backgroundColor: 'rgba(59, 130, 246, 0.1)', borderLeftColor: '#3B82F6'}}>
          <h4 style={{marginTop: 0}}>Passo Fundamental</h4>
          <p>
            Defina a "natureza" de cada categoria. Isso é essencial para que o sistema
            calcule seu <strong>Ponto de Equilíbrio</strong> e <strong>Margem de Contribuição Total</strong>.
          </p>
          <ul>
            <li><strong>Receita:</strong> Qualquer entrada de dinheiro (ex: "Vendas").</li>
            <li><strong>Custo Variável:</strong> Custos que aumentam se você vender mais (ex: "Fornecedores", "Impostos").</li>
            <li><strong>Custo Fixo:</strong> Custos que não mudam, vendendo ou não (ex: "Aluguel", "Assinaturas").</li>
          </ul>
        </div>

        {errorTypes && <p style={{ color: 'red' }}>Erro: {errorTypes}</p>}
        {successTypes && <div className="success-message" style={{marginBottom: '1rem'}}>{successTypes}</div>}
        
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', maxHeight: '300px', overflowY: 'auto', border: '1px solid var(--cor-borda)', padding: '1rem', borderRadius: '8px' }}>
          {categoryTypes.length === 0 && <p>Nenhuma categoria encontrada. Faça um upload primeiro.</p>}
          
          {categoryTypes.map(cat => (
            <div key={cat.category_name} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--cor-borda-leve)', paddingBottom: '0.5rem' }}>
              <label htmlFor={`select-${cat.category_name}`} style={{fontWeight: 500}}>{cat.category_name}</label>
              <select 
                id={`select-${cat.category_name}`}
                value={cat.type}
                onChange={(e) => handleTypeChange(cat.category_name, e.target.value)}
                style={{padding: '0.5rem', borderRadius: '4px'}}
              >
                <option value="NaoClassificado">-- Selecione um Tipo --</option>
                <option value="Receita">Receita</option>
                <option value="Custo Fixo">Custo Fixo</option>
                <option value="Custo Variável">Custo Variável</option>
              </select>
            </div>
          ))}
        </div>
        
        <button onClick={handleSaveTypes} style={{marginTop: '1rem', width: '100%'}}>
          Salvar Tipos de Categoria
        </button>
      </div>
    );
  };

  // --- [NOVO RENDER V4.0] ---
  /**
   * Renderiza a Seção 2: Definição de Metas (OKR)
   */
  const renderMetasSection = () => {
    return (
      <div style={{ marginBottom: '2rem' }}>
        <h2>2. Definição de Metas (OKR)</h2>
        <div style={{...infoBoxStyle, backgroundColor: 'rgba(16, 185, 129, 0.1)', borderLeftColor: '#10B981'}}>
          <h4 style={{marginTop: 0}}>O Próximo Nível</h4>
          <p>
            Defina seus objetivos financeiros. O dashboard principal mostrará seu progresso
            em tempo real em relação a estas metas.
          </p>
        </div>

        {/* Seletor de Período para as Metas */}
        <div style={{marginBottom: '1rem'}}>
          <label htmlFor="period-select" style={{fontWeight: 500, marginRight: '10px'}}>Período da Meta:</label>
          <select 
            id="period-select"
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
            style={{padding: '0.5rem', borderRadius: '4px'}}
          >
            <option value="this_month">Este Mês</option>
            <option value="last_month">Mês Passado</option>
            <option value="last_90_days">Últimos 90 Dias</option>
          </select>
        </div>

        {isLoadingMetas && <p>Carregando metas...</p>}
        {errorMetas && <p style={{ color: 'red' }}>Erro: {errorMetas}</p>}
        {successMetas && <div className="success-message" style={{marginBottom: '1rem'}}>{successMetas}</div>}

        {/* Inputs para as Metas */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div className="input-group">
            <label htmlFor="meta-receitaTotal">Meta de Receita Total (R$)</label>
            <input 
              type="number"
              id="meta-receitaTotal"
              name="receitaTotal"
              placeholder="Ex: 30000"
              value={metas.receitaTotal}
              onChange={handleMetaChange}
            />
          </div>
          
          <div className="input-group">
            <label htmlFor="meta-lucroLiquido">Meta de Lucro Líquido (R$)</label>
            <input 
              type="number"
              id="meta-lucroLiquido"
              name="lucroLiquido"
              placeholder="Ex: 5000"
              value={metas.lucroLiquido}
              onChange={handleMetaChange}
            />
          </div>

          <div className="input-group">
            <label htmlFor="meta-custosFixos">Meta de Custos Fixos (R$)</label>
            <input 
              type="number"
              id="meta-custosFixos"
              name="custosFixos"
              placeholder="Ex: -8000 (use valor negativo)"
              value={metas.custosFixos}
              onChange={handleMetaChange}
            />
          </div>

          <div className="input-group">
            <label htmlFor="meta-custosVariaveis">Meta de Custos Variáveis (R$)</label>
            <input 
              type="number"
              id="meta-custosVariaveis"
              name="custosVariaveis"
              placeholder="Ex: -12000 (use valor negativo)"
              value={metas.custosVariaveis}
              onChange={handleMetaChange}
            />
          </div>
        </div>
        
        <button onClick={handleSaveMetas} style={{marginTop: '1rem', width: '100%'}}>
          Salvar Metas
        </button>
      </div>
    );
  };
  // --- [FIM DO NOVO BLOCO] ---


  // Objeto de estilo reutilizado
  const infoBoxStyle = {
    padding: '1rem',
    margin: '1rem 0',
    fontSize: '0.9rem',
    borderRadius: '4px'
  };

  // --- RENDER PRINCIPAL ATUALIZADO ---
  // Renderiza as DUAS seções
  return (
    <div className="card" style={{ width: '80%', maxWidth: '800px' }}>
      <Link to="/app" style={{ alignSelf: 'flex-start', marginBottom: '1rem' }}>← Voltar para o Início</Link>
      
      {/* SEÇÃO 1: TIPOS DE CATEGORIA */}
      {renderCategoryTypeSection()}
      
      <hr style={{margin: '2rem 0', border: 'none', borderBottom: '1px solid var(--cor-borda)'}} />

      {/* SEÇÃO 2: DEFINIÇÃO DE METAS (OKR) */}
      {renderMetasSection()}

    </div>
  );
}

export default ConfigPage;
