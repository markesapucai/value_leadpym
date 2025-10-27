import React, { useState, useEffect } from 'react';
import HorizontalBarChart from '../components/HorizontalBarChart';
import LineChartComponent from '../components/LineChartComponent';
import LucratividadeProduto from '../components/LucratividadeProduto';
import { toast } from 'react-toastify';
import CategoriaLinha from '../components/CategoriaLinha';
//import SumarioIA from './SumarioIA';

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


const TransactionModal = ({ isOpen, onClose, transactions, category }) => {
  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <button onClick={onClose} className="modal-close-button">&times;</button>
        <h3>Transações de "{category}"</h3>
        <div className="transaction-table-container">
          <table>
            <thead>
              <tr>
                <th>Data</th>
                <th>Descrição</th>
                <th style={{ textAlign: 'right' }}>Valor</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((t, index) => (
                <tr key={t.id || index}>
                  <td>{new Date(t.Data).toLocaleDateString('pt-BR')}</td>
                  <td>{t.Descrição}</td>
                  <td style={{ textAlign: 'right' }}>{formatarMoeda(t.Valor)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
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
  const [categoryFilter, setCategoryFilter] = useState('all');
  
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalContent, setModalContent] = useState({ transactions: [], category: '' });
  
  const [isReportLoading, setIsReportLoading] = useState(false);

  // Estados para a lógica de "Salvar em Lote" que já funciona
  const [categorizationError, setCategorizationError] = useState(null);
  const [pendingCategorizations, setPendingCategorizations] = useState({});

  // Efeito que busca os dados quando o componente monta ou o período muda
  useEffect(() => {
    const fetchDashboardData = async () => {
      setIsLoading(true);
      setError(null);
      setPendingCategorizations({});
      const token = localStorage.getItem('authToken');

      let url = `http://127.0.0.1:5000/api/dashboard-data?period=${selectedPeriod}`;
      if (categoryFilter !== 'all') {
        url += `&category=${encodeURIComponent(categoryFilter)}`;
      }

      try {
        const response = await fetch(url, { headers: { 'Authorization': `Bearer ${token}` } });
        const data = await response.json();
        if (!response.ok) throw new Error(data.msg || 'Falha ao buscar dados.');
        setAnalysisData(data);
        if (data.analise && data.analise.transacoesNaoCategorizadas) {
                    const initialSuggestions = {};
                    data.analise.transacoesNaoCategorizadas.forEach(transacao => {
                        // Se a IA sugeriu algo, já adicionamos à nossa lista de "pendências"
                        if (transacao.suggestedCategory) {
                            initialSuggestions[transacao.Entidade] = transacao.suggestedCategory;
                        }
                    });
                    setPendingCategorizations(initialSuggestions);
                    console.log("Sugestões da IA pré-populadas:", initialSuggestions);
                }
      } catch (err) {
        setError(err.message);
        toast.error(err.message);
      } finally {
        setIsLoading(false);
      }
    };
    fetchDashboardData();
  }, [selectedPeriod, categoryFilter]); // Roda de novo se 'selectedPeriod' mudar

  const handleBarClick = (categoryName) => {
    if (!analysisData || !analysisData.analise || !analysisData.analise.rawTransactions) {
      toast.warn("Dados de transação não estão disponíveis para detalhamento.");
      return;
    }

    // Filtra a lista completa de transações para encontrar apenas as da categoria clicada
    const transactionsForCategory = analysisData.analise.rawTransactions.filter(t => {
      // Lida com o caso de "Não Categorizado"
      if (categoryName === 'Não Categorizado') {
        return !t.Categoria; // Pega transações onde a categoria é nula ou vazia
      }
      return t.Categoria === categoryName;
    });

    // A MÁGICA: Agora estamos usando as ferramentas!
    setModalContent({
      transactions: transactionsForCategory,
      category: categoryName
    });
    setIsModalOpen(true); // Abre o modal
  };

  // As funções de salvar em lote continuam aqui, mas agora usam 'setAnalysisData'
  const handleCategorySelectionChange = (entidade, categoria) => {
    setPendingCategorizations(prev => ({ ...prev, [entidade]: categoria }));
  };

  const handleBulkSaveRules = async () => {
    const token = localStorage.getItem('authToken');
    const rulesToSave = Object.entries(pendingCategorizations)
      // eslint-disable-next-line no-unused-vars
      .filter(([entidade, categoria]) => categoria)
      .map(([entidade, categoria]) => ({ entidade: entidade, categoria: categoria }));

    if (rulesToSave.length === 0) {
        toast.info("Nenhuma nova categoria foi selecionada para salvar.");
        return;
    }

    try {
      const response = await fetch('http://127.0.0.1:5000/api/bulk-save-rules', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        }, body: JSON.stringify({ rules: rulesToSave })
      });

      const data = await response.json();
      if (!response.ok) throw new Error(data.msg || "Erro ao salvar regras.");
        
      toast.success(data.msg);

      setPendingCategorizations({});

      // Atualiza o estado local para remover os itens
      if (selectedPeriod === 'this_month') {
            setSelectedPeriod('this_month_refresh'); 
            setTimeout(() => setSelectedPeriod('this_month'), 0);
        } else {
            setSelectedPeriod('this_month');
        }

    } catch (error) {
      toast.error(error.message);
      setCategorizationError(error.message);
    }
  };


  const handleGenerateReport = async () => {
        // 1. Iniciar o loading e informar o usuário via toast
        setIsReportLoading(true);
        toast.info("Gerando seu relatório... A IA pode levar alguns segundos.");
        
        const token = localStorage.getItem('authToken');
        
        try {
            const response = await fetch('http://127.0.0.1:5000/api/generate-report', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ period: selectedPeriod }) // Envia o período atual
            });
            
            const data = await response.json();
            
            if (!response.ok) {
                toast.error(data.msg || "Erro ao gerar relatório.");
                throw new Error(data.msg || "Erro ao gerar relatório.");
            }
            
            const reportText = data.report_text;
            
            // 2. Lógica para DOWNLOAD do arquivo TXT/MD
            const blob = new Blob([reportText], { type: 'text/plain;charset=utf-8' });
            const url = URL.createObjectURL(blob);
            const link = document.createElement('a');
            
            // Gera um nome de arquivo
            const fileName = `Relatorio_Financeiro_LeadPym_${selectedPeriod}_${new Date().toLocaleDateString('pt-BR').replace(/\//g, '-')}.md`;
            
            link.href = url;
            link.download = fileName; // O nome do arquivo para download
            
            // Simula o clique para iniciar o download
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            URL.revokeObjectURL(url); // Libera o objeto URL

            toast.success("Relatório gerado e download iniciado com sucesso!");
            
        } catch (err) {
            // O erro já foi reportado pelo toast
            console.error(err);
        } finally {
            setIsReportLoading(false);
        }
    };
    
    // Renderização condicional para loading, erro ou sem dados
  if (isLoading) return <div className="card"><h2>Carregando sua análise...</h2></div>;
  if (error) return <div className="card error-message"><h2>Erro ao carregar dados</h2><p>{error}</p></div>;

  const { analise, avisos, availableCategories } = analysisData;
  const isDataEmpty = !isLoading && !error && analise && analise.kpis.receitaTotal === 0;

  if (isDataEmpty) {
      return (
          <div className="card empty-state-card" style={{ maxWidth: '600px', textAlign: 'center', padding: '2rem' }}>
              <h2 style={{marginTop: 0}}>Bem-vindo ao seu Dashboard!</h2>
              <p>Parece que você ainda não tem nenhum dado financeiro para analisar.</p>
              <p>Para começar a mágica, faça o seu primeiro upload de extrato.</p>

              <Link to="/app" className="cta-button" style={{textDecoration: 'none', marginTop: '1rem'}}>
                  Fazer Primeiro Upload
              </Link>
          </div>
      );
  }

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

  const hasUncategorized = analise.transacoesNaoCategorizadas && analise.transacoesNaoCategorizadas.length > 0;
  const isMargemConfigurada = analise.isMargemContribuicaoReal === true; 
  const isButtonLoading = isReportLoading;
  const canGenerateReport = !hasUncategorized && isMargemConfigurada && !isButtonLoading;

  const calcularTotalAssinaturas = (assinaturas) => {
    if (!assinaturas || assinaturas.length === 0) return 0;
    return assinaturas.reduce((total, [, valor]) => total + valor, 0);
  };

  return (
    <div className="card" style={{ minWidth: '800px', maxWidth: '1200px', width: '100%' }}>
      <TransactionModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        transactions={modalContent.transactions}
        category={modalContent.category}
      />

      <div style={{
        marginBottom: '1rem', textAlign: 'right',
        display: 'flex',
        flexDirection: 'row',
        justifyContent: 'space-between',
        }}>
          <div className="filter-group">
            <label htmlFor="category-filter">Filtrar por Categoria:</label>
            <select
              id="category-filter"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
            >
              <option value="all">Todas as Categorias</option>
              {availableCategories && availableCategories.map(cat => (
                <option key={cat} value={cat}>{cat}</option>
              ))}
            </select>
          </div>
          <div>
            <label>Período: </label>
            <select value={selectedPeriod} onChange={(e) => setSelectedPeriod(e.target.value)}>
              <option value="this_month">Este Mês</option>
              <option value="last_month">Mês Passado</option>
              <option value="last_90_days">Últimos 90 Dias</option>
            </select>
          </div>
      </div>
      <div style={{ width: '100%', display: 'flex', justifyContent: 'center', alignItems: 'center', flexDirection: 'column', marginBottom: '5%' }}>
        <img src="/logo.png" alt="Leadpym Logo" style={{ height: '100px' }} />
        <h2 style={{ margin: '0', color: 'var(--cor-texto-claro)', fontWeight: '300', fontSize: '1.2rem' }}>Inteligência Financeira para o seu Negócio</h2>
      </div>
      {avisos && avisos.length > 0 && (
        <div style={{
          textAlign: 'left',
          padding: '1.5rem',
          marginBottom: '2rem',
          width: '100%',
          boxSizing: 'border-box'
        }}>
          <h4 style={{ marginTop: 0, color: 'var(--cor-primaria-verde)' }}>Relatório de Importação:</h4>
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
            <div className="dashboard-section-black" style={{ width: '48%' }}><h3>Ranking de Despesas (Categoria)</h3><HorizontalBarChart data={analise.rankingDespesas} nameKey="name" dataKey="valor" fillColor="#d9534f" /></div>
            <div></div>
            <div className="dashboard-section-black" style={{ width: '48%' }}><h3>Top 5 Fornecedores</h3>
              {/*<HorizontalBarChart
                        data={(Array.isArray(analise.rankingDespesas) ? analise.rankingDespesas : []).map(item => ({ name: item[0], value: item[1] }))}
                        onBarClick={handleBarClick} // Passando a nova função de callback
                    />*/}
              <HorizontalBarChart data={analise.topFornecedores} onBarClick={handleBarClick} nameKey="name" dataKey="valor" fillColor="#f0ad4e" />
            </div>
          </div>
          <hr />
          <div style={{ display: 'flex', justifyContent: 'space-around', textAlign: 'left', width: '100%' }}>
            <div className="dashboard-section-black" style={{ width: '48%' }}>
              <h3> Margem de Contribuição por Produto</h3>
              <ul>{renderRankingList(analise.margemContribuicaoPorProduto)}</ul>
            </div>
            <div className="dashboard-section-black" style={{ width: '48%' }}><h3>Top 5 Clientes</h3><ul>{renderRankingList(analise.topClientes)}</ul></div>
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
                <p>Encontramos {analise.transacoesNaoCategorizadas.length} novas transações. Ensine ao sistema como categorizá-las para o futuro:</p>
                
                {categorizationError && <div className="error-message">{categorizationError}</div>}

                <div>
                  {analise.transacoesNaoCategorizadas.map(transacao => (
                    <CategoriaLinha 
                      key={transacao.Entidade} // Usando Entidade como chave única
                      transacao={transacao}
                      availableCategories={availableCategories}
                      onCategoryChange={handleCategorySelectionChange}
                    />
                  ))}
                </div>

                <button onClick={handleBulkSaveRules} style={{ marginTop: '1rem' }}>
                  Salvar Alterações
                </button>
              </div>
            </>
          )}
        </>
      )}
      <div style={{
        marginBottom: '1rem', textAlign: 'right',
        display: 'flex',
        flexDirection: 'row',
        justifyContent: 'space-between',
        }}>
        <button onClick={onReset} style={{ marginTop: '2rem' }}>Analisar Novo Arquivo</button>
        {canGenerateReport ? (
          <button onClick={handleGenerateReport} style={{ marginTop: '2rem' }} disabled={isReportLoading}>
            {isReportLoading ? "Gerando..." : "Gerar Relatório"}
          </button>
          ) : ( 
          <div className="report-prereq-warning">
              <p> Relatório bloqueado. Conclua os passos:</p>
              <ul>
                  {/* Check 1 */}
                  <li className={!hasUncategorized ? 'complete' : ''}>
                      {hasUncategorized ? '❌' : '✅'} Categorize as transações pendentes.
                  </li>
                  {/* Check 2 */}
                  <li className={isMargemConfigurada ? 'complete' : ''}>
                      {isMargemConfigurada ? '✅' : '❌'} Configure os custos variáveis (na página "Configurações").
                  </li>
              </ul>
          </div>
        )}
      </div>
    </div>
  );
}

export default DashboardComponent;