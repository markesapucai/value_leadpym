import React, { useState, useEffect } from 'react';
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
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px', borderBottom: '1px solid #eee' }}>
            <span title={transacao.Descrição || `${transacao.lançamento} - ${transacao.detalhes}`}>
                {transacao.Entidade} ({formatarMoeda(transacao.Valor)})
            </span>
            <div>
                <select value={categoriaSelecionada} onChange={handleSelectionChange} style={{ width: '200px' }}>
                    <option value="">Selecione...</option>
                    {categoriasDisponiveis.map(cat => <option  style={{ background: '#0c014dc4' }} key={cat} value={cat}>{cat}</option>)}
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

const PercentageChange = ({ value, type }) => {
    if (value === null || typeof value === 'undefined') {
        return null;
    }

    let isPositiveTrend; // Indica se a tendência é "boa" (verde) ou "ruim" (vermelha)

    switch (type) {
        case 'receita':
        case 'lucro':
            isPositiveTrend = value >= 0; // Aumento é bom
            break;
        case 'despesa':
            isPositiveTrend = value < 0; // Redução é boa (negativo)
            break;
        default:
            isPositiveTrend = value >= 0; // Padrão: aumento é bom
    }

    const color = isPositiveTrend ? 'var(--cor-sucesso-verde)' : 'var(--cor-erro-vermelho)';
    const sign = value >= 0 ? '+' : '';
    const formattedValue = `${sign}${(value * 100).toFixed(0)}%`;

    return (
        <span style={{ color, fontSize: '1rem', fontWeight: 'bold', marginLeft: '10px' }}>
            {formattedValue}
        </span>
    );
};

// ====================================================================
// --- COMPONENTE 2: O CARD DE KPI INTELIGENTE (AGORA COM CORES BASE) ---
// ====================================================================
const KpiCard = ({ title, kpiData, type }) => { // type: 'receita', 'despesa', 'lucro'
    const { current, change } = kpiData || { current: 0, change: null };

    let backgroundColor;
    switch (type) {
        case 'receita':
            backgroundColor = 'var(--cor-receita-fundo)'; // Sua cor de fundo para receita
            break;
        case 'despesa':
            backgroundColor = 'var(--cor-despesa-fundo)'; // Sua cor de fundo para despesa
            break;
        case 'lucro':
            backgroundColor = 'var(--cor-lucro-fundo)'; // Sua cor de fundo para lucro
            break;
        default:
            backgroundColor = 'var(--cor-card-padrao)'; // Cor padrão
    }

    return (
        <div className="dashboard-section-white" style={{ backgroundColor }}> {/* Aplicando a cor de fundo */}
            <h3 style={{ fontSize: '1.5rem', margin: '0 0 10px 0', color: 'var(--cor-texto-principal)' }}>{title}</h3>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <p style={{ fontSize: '1.5rem', fontWeight: 'bold', margin: 0, color: 'var(--cor-texto-principal)' }}>
                    {formatarMoeda(current)}
                </p>
                <PercentageChange value={change} type={type} /> {/* Passando o 'type' para o PercentageChange */}
            </div>
        </div>
    );
};

// ====================================================================
// 3. O Componente "Pai" (DashboardComponent) agora tem toda a lógica
// ====================================================================
function DashboardComponent({ onReset }) { // ELE NÃO RECEBE MAIS 'data: initialData'
    const [analysisData, setAnalysisData] = useState(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);
    const [selectedPeriod, setSelectedPeriod] = useState('this_month');
    
    // Estados para a lógica de "Salvar em Lote" que já funciona
    const [categorizationError, setCategorizationError] = useState(null);
    const [pendingCategorizations, setPendingCategorizations] = useState({});

    // Efeito que busca os dados quando o componente monta ou o período muda
    useEffect(() => {
        const fetchDashboardData = async () => {
            setIsLoading(true);
            setError(null);
            const token = localStorage.getItem('authToken');

            try {
                const response = await fetch(`http://127.0.0.1:5000/api/dashboard-data?period=${selectedPeriod}`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                if (!response.ok) throw new Error('Falha ao buscar dados do dashboard.');
                const data = await response.json();
                setAnalysisData(data); // Salva o objeto inteiro que vem da API

            } catch (err) {
                setError(err.message);
                toast.error(err.message);
            } finally {
                setIsLoading(false);
            }
        };
        fetchDashboardData();
    }, [selectedPeriod]); // Roda de novo se 'selectedPeriod' mudar

    // As funções de salvar em lote continuam aqui, mas agora usam 'setAnalysisData'
    const handleCategorySelectionChange = (entidade, categoria) => {
      setPendingCategorizations(prev => ({ ...prev, [entidade]: categoria }));
    };

    const handleBulkSaveRules = async () => {
        const token = localStorage.getItem('authToken');
        const rulesToSave = Object.entries(pendingCategorizations).map(([entidade, categoria]) => ({ entidade, categoria }));
        if (rulesToSave.length === 0) return;

        try {
            const response = await fetch('http://127.0.0.1:5000/api/bulk-save-rules', { 
              method: 'POST',
              headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${token}`
              }, body: JSON.stringify({ rules: rulesToSave }) 
            });

            if (!response.ok) throw new Error("Falha ao salvar");
            
            toast.success('Regras salvas com sucesso!');
            
            // Atualiza o estado local para remover os itens
            setAnalysisData(prevData => ({
                ...prevData,
                analise: {
                    ...prevData.analise,
                    transacoesNaoCategorizadas: prevData.analise.transacoesNaoCategorizadas.filter(
                        t => !pendingCategorizations[t.Entidade]
                    )
                }
            }));
            setPendingCategorizations({});
        } catch (error) {
            toast.error(error.message);
            setCategorizationError(error.message);
        }
    };


    // Renderização condicional para loading, erro ou sem dados
    if (isLoading) return <div className="card"><h2>Carregando sua análise...</h2></div>;
    if (error) return <div className="card error-message"><h2>Erro ao carregar dados</h2><p>{error}</p></div>;
    if (!analysisData || !analysisData.analise) {
        return (
            <div className="card">
                <h2>Nenhuma transação encontrada</h2>
                <p>Não há dados para o período selecionado. Tente fazer um upload.</p>
                <button onClick={onReset}>Fazer Novo Upload</button>
            </div>
        );
    }
    
    // Seus dados agora estão em 'analysisData.analise' e 'analysisData.avisos'
    const { analise, avisos } = analysisData;

    const calcularTotalAssinaturas = (assinaturas) => {
    if (!assinaturas || assinaturas.length === 0) return 0;
    return assinaturas.reduce((total, [, valor]) => total + valor, 0);
    };

  return (
    <div className="card" style={{ minWidth: '800px', maxWidth: '1200px', width: '100%' }}>
      <div style={{ marginBottom: '1rem', textAlign: 'right' }}>
        <label>Período: </label>
        <select value={selectedPeriod} onChange={(e) => setSelectedPeriod(e.target.value)}>
          <option value="this_month">Este Mês</option>
          <option value="last_month">Mês Passado</option>
          <option value="last_90_days">Últimos 90 Dias</option>
        </select>
      </div>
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
          <div style={{ display: 'flex', justifyContent: 'space-around', margin: '1rem 0', gap: '1rem' }}>
            <KpiCard title="Receita Total" kpiData={analise.kpis.receitaTotal} type="receita" />
            <KpiCard title="Despesa Total" kpiData={analise.kpis.despesaTotal} type="despesa" />
            <KpiCard title="Lucro Líquido" kpiData={analise.kpis.lucroLiquido} type="lucro" />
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