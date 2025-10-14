import React, { useState } from 'react';
import HorizontalBarChart from './HorizontalBarChart';
import LineChartComponent from './LineChartComponent';
import LucratividadeProduto from './LucratividadeProduto';
import { toast } from 'react-toastify';

const CategoriaLinha = ({ transacao, onCategoryChange }) => {
  const [categoriaSelecionada, setCategoriaSelecionada] = useState('');
  const categoriasDisponiveis = ["Vendas", "Fornecedores", "Impostos", "Recursos Humanos", "Operacional", "Marketing", "Assinaturas", "Outras Despesas"];

  const handleSelectionChange = (event) => {
    const novaCategoria = event.target.value;
    setCategoriaSelecionada(novaCategoria); 
    onCategoryChange(transacao.Entidade, novaCategoria); 
  };

  return (
    <div style={{ 
        display: 'flex', 
        justifyContent: 'space-between', 
        alignItems: 'center', 
        padding: '10px 15px', 
        borderBottom: '1px solid #444', 
        borderRadius: '5px', 
        marginBottom: '5px' }}> 
      <span title={transacao.Descrição || `${transacao.lançamento} - ${transacao.detalhes}`}>
        {transacao.Entidade} ({formatarMoeda(transacao.Valor)})
      </span>
      <div className="categorize-controls">
        <select 
          value={categoriaSelecionada} 
          onChange={handleSelectionChange} // <-- CONECTADO À NOSSA NOVA FUNÇÃO
        >
          <option value="">Selecione...</option>
          {categoriasDisponiveis.map(cat => <option key={cat} value={cat}>{cat}</option>)}
        </select>
      </div>
    </div>
  );
};

// ====================================================================
// 2. Funções Auxiliares (permanecem iguais)
// ====================================================================
const formatarMoeda = (valor) => {
  if (typeof valor !== 'number') return 'R$ 0,00';
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

const renderRankingList = (rankingData) => {
  if (!rankingData || rankingData.length === 0) return <li>Nenhuma informação encontrada.</li>;
  return rankingData.map(([item, valor]) => <li key={item}>{item}: {formatarMoeda(valor)}</li>);
};

const renderAlertasList = (alertas) => {
    if (!alertas || alertas.length === 0) {
        return <li>Nenhum insight de variação encontrado.</li>;
    }
    return alertas.map((alerta, index) => {
        const isWarning = alerta.includes('⚠️');
        return <li key={index} style={{ color: isWarning ? '#d9534f' : '#5cb85c', fontWeight: 'bold' }}>{alerta}</li>;
    });
};

// ====================================================================
// 3. O Componente "Pai" (DashboardComponent) agora tem toda a lógica
// ====================================================================
function DashboardComponent({ data: initialData, onReset }) {
  const [data, setData] = useState(initialData);
  const [categorizationError, setCategorizationError] = useState(null); // <-- A "LÂMPADA" INSTALADA
  const [pendingCategorizations, setPendingCategorizations] = useState({});

  const { analise, avisos } = data;

  const handleCategorySelectionChange = (entidade, categoria) => {
    setPendingCategorizations(prev => ({
      ...prev,
      [entidade]: categoria
    }));
  };

  // VERSÃO FINAL E SEGURA - AGORA NO LUGAR CERTO!
  const handleBulkSaveRules = async () => {
    const token = localStorage.getItem('authToken');
    setCategorizationError(null);

    // Transforma nosso objeto de anotações em uma lista que a API espera
    const rulesToSave = Object.entries(pendingCategorizations).map(([entidade, categoria]) => ({
      entidade,
      categoria
    }));

    if (rulesToSave.length === 0) return; // Não faz nada se não houver mudanças

    try {
      // Chamada para uma NOVA ROTA no backend
      const response = await fetch('http://127.0.0.1:5000/api/bulk-save-rules', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ rules: rulesToSave }),
      });
      
      const responseData = await response.json();
      if (!response.ok) throw new Error(responseData.msg || 'Falha ao salvar as regras.');

      // Sucesso! Limpa as transações salvas da tela e reseta as anotações
      setData(prevData => ({
        ...prevData,
        analise: {
          ...prevData.analise,
          transacoesNaoCategorizadas: prevData.analise.transacoesNaoCategorizadas.filter(
            t => !pendingCategorizations[t.Entidade]
          )
        }
      }));
      setPendingCategorizations({});
      // AQUI VAMOS COLOCAR UMA MENSAGEM DE SUCESSO ELEGANTE DEPOIS
      toast.success('Regras salvas com sucesso!')

    } catch (error) {
      console.error("Erro ao salvar regras em lote:", error);
      setCategorizationError(error.message);
      toast.error(error.message || 'Falha ao salvar as regras.');
    }
  };
  
  // (O resto do seu código, como calcularTotalAssinaturas, continua aqui)
  const calcularTotalAssinaturas = (assinaturas) => {
    if (!assinaturas || assinaturas.length === 0) return 0;
    return assinaturas.reduce((total, [, valor]) => total + valor, 0);
  };

  return (
    <div className="card" style={{ minWidth: '800px', maxWidth: '1200px', width: '100%' }}>
      <div style={{ width: '100%', display: 'flex', justifyContent: 'center', alignItems: 'center', flexDirection: 'column', marginBottom: '5%'}}>
        <img src="/logo.png" alt="Leadpym Logo" style={{ height: '100px'}} />
        <h2 style={{margin: '0', color: 'var(--cor-texto-claro)', fontWeight: '300', fontSize: '1.2rem'}}>Inteligência Financeira para o seu Negócio</h2>
      </div>
      {avisos && avisos.length > 0 && (
        <div style={{ 
          textAlign: 'left', 
          padding: '1.5rem', 
          marginBottom: '2rem',
          width: '100%',
          boxSizing: 'border-box'
        }}>
      <h4 style={{marginTop: 0, color: 'var(--cor-primaria-verde)'}}>Relatório de Importação:</h4>
      <ul style={{ maxHeight: '100px', overflowY: 'auto', paddingLeft: '20px', color: 'var(--cor-texto-claro)' }}>
       {avisos.filter(aviso => !aviso.startsWith('IA identificou')).map((aviso, index) => (
          <li key={index}>{aviso}</li>
        ))}
     </ul>
   </div>
)}

      {!analise ? (
        <div><h2>Falha na Análise</h2><p>Não foi possível gerar o dashboard.</p></div>
      ) : (
        <>
          {analise.alertasVariacao && analise.alertasVariacao.length > 0 && (
            <div style={{ textAlign: 'left', border: '1px solid #4a47fd71', padding: '1rem', borderRadius: '8px', marginBottom: '2rem' }}>
              <h3>💡 Insights e Alertas Proativos</h3>
              <ul>{renderAlertasList(analise.alertasVariacao)}</ul>
            </div>
          )}
        
          <h2>Dashboard de Análise</h2>
          <div style={{ display: 'flex', justifyContent: 'space-around', margin: '1rem 0' }}>
            <div className="dashboard-section-white"><h3 style={{ color: 'var(--cor-primaria-verde)', fontSize: '1.5rem' }}>Receita Total</h3><p style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{formatarMoeda(analise.kpis.receitaTotal)}</p></div>
            <div className="dashboard-section-white"><h3 style={{ color: '#d4231dff', fontSize: '1.5rem' }}>Despesa Total</h3><p style={{  fontSize: '1.5rem', fontWeight: 'bold' }}>{formatarMoeda(analise.kpis.despesaTotal)}</p></div>
            <div className="dashboard-section-white"><h3 style={{ color: '#1a173dff', fontSize: '1.5rem', fontWeight: 'bold' }}>Lucro Líquido</h3><p style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{formatarMoeda(analise.kpis.lucroLiquido)}</p></div>
          </div>
          <hr />

          <div className="dashboard-section-black" style={{ textAlign: 'left', width: '100%', marginBottom: '2rem' }}>
            <h3>Visão Geral do Fluxo de Caixa Diário</h3>
            <LineChartComponent data={analise.fluxoCaixaDiario} />
          </div>
          <hr />
          
          <div style={{ display: 'flex', justifyContent: 'space-around', textAlign: 'left', width: '100%' }}>
            <div className="dashboard-section-black" style={{width: '48%'}}><h3>Ranking de Despesas (Categoria)</h3><HorizontalBarChart data={analise.rankingDespesas} nameKey="name" dataKey="valor" fillColor="#d9534f"/></div>
            <div></div>
            <div className="dashboard-section-black" style={{width: '48%'}}><h3>Top 5 Fornecedores</h3><HorizontalBarChart data={analise.topFornecedores} nameKey="name" dataKey="valor" fillColor="#f0ad4e"/></div>
          </div>
          <hr />
          <div style={{ display: 'flex', justifyContent: 'space-around', textAlign: 'left', width: '100%' }}>
          <div className="dashboard-section-black" style={{width: '48%'}}>
            <h3> Margem de Contribuição por Produto</h3>
            <ul>{renderRankingList(analise.margemContribuicaoPorProduto)}</ul>
          </div>
            <div className="dashboard-section-black" style={{width: '48%'}}><h3>Top 5 Clientes</h3><ul>{renderRankingList(analise.topClientes)}</ul></div>
          </div>
          <hr />
          <div style={{ textAlign: 'left', marginTop: '2rem' }}>
            <h3>Detecção de Assinaturas</h3>
            <p>Despesas recorrentes identificadas com base no seu extrato.</p>
            <ul>{renderRankingList(analise.assinaturas)}</ul>
            <div style={{ textAlign: 'right', fontWeight: 'bold', marginTop: '1rem' }}>Custo Mensal Estimado: {formatarMoeda(calcularTotalAssinaturas(analise.assinaturas))}</div>
          </div>
          <hr />

          {analise.transacoesNaoCategorizadas && analise.transacoesNaoCategorizadas.length > 0 && (
            <>
          <hr />
          <div className="dashboard-section-black" style={{ textAlign: 'left', marginTop: '2rem' }}>
            <h3>Ensine o LeadPym (Transações para Categorizar)</h3>
            <p>Categorize as entidades abaixo e o sistema aprenderá para as próximas importações.</p>
            {/* Adicionando a exibição do erro que criamos */}
            {categorizationError && <div className="error-message">{categorizationError}</div>}
            <div style={{ maxHeight: '300px', overflowY: 'auto', border: '1px solid #ddd', borderRadius: '8px' }}>
              {analise.transacoesNaoCategorizadas.map((transacao, index) => (
              <CategoriaLinha key={index} transacao={transacao} onCategoryChange={handleCategorySelectionChange} />
            ))}
            </div>
            <button onClick={handleBulkSaveRules} style={{marginTop: '1rem'}}>
              Salvar Alterações
            </button>
          </div>
        </>
          )}
        </>
      )}
      
      <button onClick={onReset} style={{marginTop: '2rem'}}>Analisar Novo Arquivo</button>
    </div>
  );
}

export default DashboardComponent;