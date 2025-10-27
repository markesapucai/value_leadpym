/* eslint-disable no-irregular-whitespace */
import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import MultiSelectComponent from '../components/MultiSelectComponent';

function ConfigPage() {
  const [products, setProducts] = useState([]);
  const [availableCostEntities, setAvailableCostEntities] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState('');

  // useEffect para buscar os dados da API quando a página carregar
  useEffect(() => {
    const fetchConfigData = async () => {
      const token = localStorage.getItem('authToken');
      try {
        const response = await fetch('http://127.0.0.1:5000/api/products-config', {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!response.ok) {
          throw new Error('Falha ao buscar dados de configuração.');
        }
        const data = await response.json();
        setProducts(data.products);
        setAvailableCostEntities(data.available_cost_entities);
      } catch (err) {
        setError(err.message);
      } finally {
        setIsLoading(false);
      }
    };
    fetchConfigData();
  }, []); // O array vazio [] garante que isso rode apenas uma vez

  // Função para lidar com a mudança de seleção de categorias para um produto
    const handleEntityChange = (productId, selectedIds) => {
    // Pega os objetos completos das entidades selecionadas
    const selectedEntities = availableCostEntities.filter(entity => 
      selectedIds.includes(entity.id.toString())
    );

    // Atualiza o estado dos produtos
    setProducts(prevProducts =>
      prevProducts.map(p =>
        p.id === productId
          ? { ...p, cost_rules: selectedEntities } // Atualiza as regras de custo do produto específico
          : p // Deixa os outros produtos como estão
      )
    );
  };

  // Função para salvar as associações (vamos implementar a chamada da API em breve)
  const handleSave = async (productId) => {
    const productToSave = products.find(p => p.id === productId);
    if (!productToSave) return;
    const selectedRuleIds = productToSave.cost_rules.map(r => r.id); // Pega IDs das REGRAS
    const token = localStorage.getItem('authToken');

    // Limpa mensagens antigas
    setError(null);
    setSuccessMessage('');

    try {
        const response = await fetch(`http://127.0.0.1:5000/api/products/${productId}/associate-rules`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({ rule_ids: selectedRuleIds })
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.msg || 'Falha ao salvar as associações.');
        }

        setSuccessMessage(data.msg);
        setProducts(produtosAtuais =>
            produtosAtuais.filter(p => p.id !== productId)
        );

    } catch (err) {
        setError(err.message);
    } finally {
        // Limpa a mensagem de sucesso após 3 segundos
        setTimeout(() => setSuccessMessage(''), 3000);
    }
};

  if (isLoading) return <p>Carregando configurações...</p>;
  if (error) return <p style={{ color: 'red' }}>Erro: {error}</p>;
  if (!isLoading && !error && products.length === 0) {
        return (
            <div className="card" style={{ width: '80%', maxWidth: '800px', textAlign: 'center' }}>
                <Link to="/app" style={{ alignSelf: 'flex-start', marginBottom: '1rem' }}>← Voltar para o Início</Link>
                <h2>Configuração de Produtos e Custos</h2>
                <div style={{ 
                    backgroundColor: 'rgba(74, 222, 128, 0.1)', 
                    padding: '2rem', 
                    margin: '2rem 0', 
                    borderRadius: '8px',
                    borderLeft: '4px solid var(--cor-sucesso-verde, #4CAF50)' /* Verde sucesso */
                }}>
                    <h3 style={{marginTop: 0}}> Tudo Pronto!</h3>
                    <p>Parabéns! Todos os seus produtos de receita foram configurados com seus custos variáveis.</p>
                    <p>Sua análise de Margem de Contribuição agora está completa e precisa.</p>
                </div>
            </div>
        );
      }
  return (
    <div className="card" style={{ width: '80%', maxWidth: '800px' }}>
      <Link to="/app" style={{ alignSelf: 'flex-start', marginBottom: '1rem' }}>← Voltar para o Início</Link>
      <h2>Configuração de Produtos e Custos</h2>
      <div style={{
          backgroundColor: 'rgba(74, 222, 128, 0.1)', 
          borderLeft: '4px solid var(--cor-primaria)',
          padding: '1rem',
          margin: '1rem 0',
          fontSize: '0.9rem'
        }}>
          <h4 style={{marginTop: 0}}>Como associar corretamente?</h4>
          <p>
            Para obter a <strong>Margem de Contribuição</strong> real de um produto, associe apenas os custos que são <strong>variáveis e diretos</strong>.
          </p>
          <p>
            Faça a si mesmo a <strong>"Pergunta de Ouro"</strong>: <i>"Se eu vender UMA unidade a mais deste produto, este custo específico aumenta?"</i>
          </p>
          <p>
            ✅ <strong>Associe:</strong> Matéria-prima, embalagens, comissões de venda.
            <br/>
            ❌ <strong>NÃO Associe:</strong> Aluguel, salários, assinaturas de software, marketing.
          </p>
      </div>

      <p>Associe as categorias de despesa a cada um dos seus produtos de receita. Isso é essencial para calcular a Margem de Contribuição.</p>
      
      {successMessage && <div className="success-message" style={{marginBottom: '1rem'}}>{successMessage}</div>}

      <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: '2rem' }}>
        {products.map(product => (
          <div key={product.id} style={{ borderBottom: '1px solid var(--cor-borda)', paddingBottom: '1rem' }}>
            <h4 style={{ marginBottom: '0.5rem' }}>Produto: {product.name}</h4>
            <label>Selecione as categorias de custo associadas:</label>
            <MultiSelectComponent
                options={availableCostEntities} // <-- Passando a nova lista de entidades
                value={product.cost_rules} // <-- O produto agora tem 'cost_rules'
                onChange={(selectedIds) => handleEntityChange(product.id, selectedIds)} // Renomeado para clareza
            />
            <button onClick={() => handleSave(product.id)} style={{marginTop: '1rem'}}>
              Salvar Associação
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

export default ConfigPage;