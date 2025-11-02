/* eslint-disable no-irregular-whitespace */
import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
// import MultiSelectComponent from '../components/MultiSelectComponent'; // <-- Não é mais necessário

function ConfigPage() {
  // --- Estados para a Gestão de Tipos de Categoria ---
  const [categoryTypes, setCategoryTypes] = useState([]);
  const [isLoadingTypes, setIsLoadingTypes] = useState(true);
  const [errorTypes, setErrorTypes] = useState(null);
  const [successTypes, setSuccessTypes] = useState('');

  // --- [REMOVIDO] ---
  // Todos os estados relacionados à "Configuração de Produto" foram removidos
  // (products, availableCostEntities, isLoadingConfig, etc.)
  // --- [FIM DA REMOÇÃO] ---
  
  // useEffect para buscar APENAS os dados de Tipos de Categoria
  useEffect(() => {
    const fetchCategoryTypes = async () => {
      const token = localStorage.getItem('authToken');
      setErrorTypes(null);
      setIsLoadingTypes(true);

      try {
        // Fetch para a nova Seção 1 (Tipos de Categoria)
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
    
    fetchCategoryTypes();
  }, []); // O array vazio [] garante que isso rode apenas uma vez

  // --- Funções para a Gestão de Tipos de Categoria ---

  /**
   * Atualiza o 'tipo' de uma categoria no estado local quando o dropdown muda.
   */
  const handleTypeChange = (categoryName, newType) => {
    setCategoryTypes(prevTypes =>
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
        body: JSON.stringify(categoryTypes) // Envia a lista inteira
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
  
  // --- [REMOVIDO] ---
  // Funções handleEntityChange e handleSaveProductConfig removidas.
  // --- [FIM DA REMOÇÃO] ---


  /**
   * Renderiza a Seção 1: Gestão de Tipos de Categoria
   */
  const renderCategoryTypeSection = () => {
    if (isLoadingTypes) return <p>Carregando tipos de categoria...</p>;
    
    return (
      <div style={{ marginBottom: '2rem' }}>
        {/* O "1." foi removido do título, pois agora é a única seção */}
        <h2>Gestão de Tipos de Categoria</h2>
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
        
        <button onClick={handleSaveTypes} style={{marginTop: '1im', width: '100%'}}>
          Salvar Tipos de Categoria
        </button>
      </div>
    );
  };

  // --- [REMOVIDO] ---
  // Função renderProductConfigSection removida.
  // --- [FIM DA REMOÇÃO] ---

  // Objeto de estilo reutilizado
  const infoBoxStyle = {
    padding: '1rem',
    margin: '1rem 0',
    fontSize: '0.9rem',
    borderRadius: '4px'
  };

  // --- RENDER PRINCIPAL ATUALIZADO ---
  // Renderiza APENAS a seção de tipos de categoria
  return (
    <div className="card" style={{ width: '80%', maxWidth: '800px' }}>
      <Link to="/app" style={{ alignSelf: 'flex-start', marginBottom: '1rem' }}>← Voltar para o Início</Link>
      
      {/* SEÇÃO 1: TIPOS DE CATEGORIA */}
      {renderCategoryTypeSection()}
      
      {/* --- [REMOVIDO] ---
        <hr />
        SEÇÃO 2: CONFIGURAÇÃO DE PRODUTO
      --- [FIM DA REMOÇÃO] --- */}

    </div>
  );
}

export default ConfigPage;