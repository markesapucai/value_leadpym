// eslint-disable-next-line no-unused-vars
import React, { useState, useEffect, useMemo } from 'react'; // <--- [A CORREÇÃO ESTÁ AQUI]
import { Link } from 'react-router-dom';
import HorizontalBarChart from '../components/HorizontalBarChart';
import LineChartComponent from '../components/LineChartComponent';
import { toast } from 'react-toastify';
import CategoriaLinha from '../components/CategoriaLinha';
//import SumarioIA from './SumarioIA';

// ====================================================================
// --- Funções Auxiliares (Movidas para o Topo) ---
// ====================================================================

const formatarMoeda = (valor) => {
  if (typeof valor !== 'number') return 'R$ 0,00';
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

const renderRankingList = (rankingData) => {
  if (!rankingData || rankingData.length === 0) return <li>Nenhuma informação encontrada.</li>;
  return rankingData.map((item, index) => {
    const name = item[0]; // Formato [['Nome', 123]]
    const value = item[1]; 
    return <li key={name || index}>{name}: {formatarMoeda(value)}</li>;
  });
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

// eslint-disable-next-line no-unused-vars
const PercentageChange = ({ value, type }) => {
  if (value === null || typeof value === 'undefined') {
    return null;
  }
  let isPositiveTrend; 
  isPositiveTrend = value >= 0;

  const color = isPositiveTrend ? 'var(--cor-sucesso-verde)' : 'var(--cor-erro-vermelho)';
  const sign = value >= 0 ? '+' : '';
  const formattedValue = `${sign}${(value * 100).toFixed(0)}%`;
  
  return (
    <span style={{ color, fontSize: '1rem', fontWeight: 'bold', marginLeft: '10px' }}>
      {formattedValue}
    </span>
  );
};

const KpiCard = ({ title, kpiData, type, unit = 'currency', description }) => { 
  const { current, change, target } = kpiData || { current: 0, change: null, target: null };
  let backgroundColor;
  switch (type) {
    case 'receita':
    case 'ticket': 
      backgroundColor = 'var(--cor-receita-fundo)'; 
      break;
    case 'despesa':
    case 'despesaOperacional': 
    case 'custosPessoais': 
    case 'breakeven': 
    case 'custosFixos': 
    case 'custosVariaveis': 
      backgroundColor = 'var(--cor-despesa-fundo)'; 
      break;
    case 'lucro':
    case 'lucroOperacional': 
    case 'margem':
    case 'percentMargemLiquida': 
      backgroundColor = 'var(--cor-lucro-fundo)';
      break;
    default:
      backgroundColor = 'var(--cor-card-padrao)';
  }
  const formattedCurrent = unit === 'percent'
    ? `${(current || 0).toFixed(1)}%`
    : formatarMoeda(current);
  const formattedTarget = target !== null && target !== undefined
    ? (unit === 'percent' ? `${target.toFixed(1)}%` : formatarMoeda(target))
    : null;
  let progressPercent = null;
  let isProgressGood = false;
  if (target !== null && target !== undefined) {
    if (target !== 0) {
      progressPercent = (current / target) * 100;
    } else {
      progressPercent = (current > 0) ? 100 : 0; 
    }
    if (type === 'receita' || type === 'lucro' || type === 'lucroOperacional' || type === 'margem' || type === 'percentMargemLiquida' || type === 'ticket') {
      isProgressGood = current >= target;
    } else if (type === 'despesa' || type === 'despesaOperacional' || type === 'custosPessoais' || type === 'custosFixos' || type === 'custosVariaveis' || type === 'breakeven') {
      isProgressGood = current <= target;
    }
  }
  return (
    <div className="dashboard-section-white" style={{ 
        backgroundColor, 
        position: 'relative', 
        flex: 1 
      }}> 
      {description && (
        <span className="kpi-tooltip">
          ?
          <span className="kpi-tooltip-text">{description}</span>
        </span>
      )}
      <h3 style={{ 
          fontSize: '1.5rem', 
          margin: '0 0 10px 0', 
          color: 'var(--cor-texto-principal)',
          minHeight: '3.6rem' 
        }}>
        {title}
      </h3>
      {formattedTarget ? (
        <div>
          <p style={{ fontSize: '1.2rem', fontWeight: 'bold', margin: 0, color: 'var(--cor-texto-principal)', lineHeight: '1.3' }}>
            {formattedCurrent}
          </p>
          <p style={{ fontSize: '0.9rem', fontWeight: 'normal', margin: 0, color: 'var(--cor-texto-claro)' }}>
            Meta: {formattedTarget}
            {progressPercent !== null && (
              <span style={{fontWeight: 'bold', marginLeft: '8px', color: (isProgressGood ? 'var(--cor-sucesso-verde)' : 'var(--cor-erro-vermelho)')}}>
                ({progressPercent.toFixed(0)}%)
              </span>
            )}
          </p>
          <PercentageChange value={change} type={type} />
        </div>
      ) : (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <p style={{ fontSize: '1.5rem', fontWeight: 'bold', margin: 0, color: 'var(--cor-texto-principal)' }}>
            {formattedCurrent}
          </p>
          <PercentageChange value={change} type={type} />
        </div>
      )}
    </div>
  );
};

// --- [ATUALIZADO V5.5] Modal de Lista de Transações ---
const TransactionModal = ({ 
  isOpen, 
  onClose, 
  transactions, 
  category, 
  onOpenSplitModal 
}) => {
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
                <th style={{ textAlign: 'center' }}>Ação</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((t, index) => (
                <tr key={t.id || index}>
                  {/* [CORREÇÃO] Usa os nomes corretos do 'rawTransactions' (DB) */}
                  <td>{new Date(t.date).toLocaleDateString('pt-BR', { timeZone: 'UTC' })}</td>
                  <td>{t.description}</td>
                  <td style={{ textAlign: 'right' }}>{formatarMoeda(t.value)}</td>
                  <td style={{ textAlign: 'center' }}>
                    <button
                      onClick={() => onOpenSplitModal(t)}
                      style={{ 
                        padding: '0.25rem 0.5rem', 
                        fontSize: '0.8rem',
                        backgroundColor: 'var(--cor-primaria-azul)',
                        border: 'none',
                        borderRadius: '4px',
                        cursor: 'pointer'
                      }}
                    >
                      Dividir ✂️
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

// --- [NOVO V5.5] O "BISTURI" (MODAL DE DIVISÃO) ---
const SplitTransactionModal = ({ 
  isOpen, 
  onClose, 
  transaction, 
  onSplitSuccess, 
  availableCategories 
}) => {
  
  const [splits, setSplits] = useState([
    { description: transaction.description, value: transaction.value, category: transaction.category || '' },
    { description: transaction.description, value: 0, category: '' }
  ]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  if (!isOpen || !transaction) return null;
  
  const totalOriginal = transaction.value;
  const totalDividido = splits.reduce((sum, s) => sum + (parseFloat(s.value) || 0), 0);
  const restante = totalOriginal - totalDividido;

  const handleSplitChange = (index, field, value) => {
    const newSplits = [...splits];
    newSplits[index][field] = value;
    setSplits(newSplits);
  };

  const addSplitLine = () => {
    setSplits([...splits, { description: transaction.description, value: 0, category: '' }]);
  };

  const removeSplitLine = (index) => {
    if (splits.length <= 2) return;
    const newSplits = splits.filter((_, i) => i !== index);
    setSplits(newSplits);
  };

  const handleSubmitSplit = async () => {
    setError(null);

    if (Math.abs(restante) > 0.01) { 
      setError(`A soma (R$ ${totalDividido.toFixed(2)}) não bate com o valor original (R$ ${totalOriginal.toFixed(2)}). Restante: R$ ${restante.toFixed(2)}`);
      return;
    }

    for (const split of splits) {
      if (!split.category || split.value === 0 || split.value === '') {
        setError("Todas as linhas da divisão devem ter um valor (diferente de zero) e uma categoria.");
        return;
      }
    }

    setIsLoading(true);
    const token = localStorage.getItem('authToken');
    
    try {
      const response = await fetch(`http://127.0.0.1:5000/api/transaction/${transaction.id}/split`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ splits: splits })
      });

      const data = await response.json();
      if (!response.ok) throw new Error(data.erro || 'Falha ao dividir transação.');
      
      toast.success(data.msg);
      onSplitSuccess(); 
    
    } catch (err) {
      setError(err.message);
      toast.error(err.message);
    } finally {
      setIsLoading(false);
    }
  };
  
  const inputStyle = {
    backgroundColor: '#333',
    color: '#fff',
    border: '1px solid #555',
    borderRadius: '4px',
    padding: '0.5rem',
  };

  return (
    <div className="modal-overlay">
      <div className="modal-content" style={{minWidth: '600px'}}>
        <button onClick={onClose} className="modal-close-button">&times;</button>
        <h3>Dividir Transação (Bisturi)</h3>
        <p>Divida a transação original em várias partes.</p>
        
        <div style={{padding: '1rem', backgroundColor: 'var(--cor-despesa-fundo)', borderRadius: '8px', marginBottom: '1rem'}}>
          <strong>Original:</strong> {transaction.description} | <strong>{formatarMoeda(transaction.value)}</strong>
        </div>

        {/* Linhas da Divisão */}
        <div style={{display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: '300px', overflowY: 'auto', paddingRight: '10px'}}>
          {splits.map((split, index) => (
            <div key={index} style={{
              display: 'grid', 
              gridTemplateColumns: '3fr 1.5fr 2fr 1fr', 
              gap: '0.5rem', 
              alignItems: 'center'
            }}>
              <input
                type="text"
                value={split.description}
                onChange={(e) => handleSplitChange(index, 'description', e.target.value)}
                style={inputStyle}
              />
              <input
                type="number"
                placeholder="Valor"
                value={split.value}
                onChange={(e) => handleSplitChange(index, 'value', e.target.value)}
                style={inputStyle}
              />
              <select
                value={split.category}
                onChange={(e) => handleSplitChange(index, 'category', e.target.value)}
                style={inputStyle}
              >
                <option value="">-- Categoria --</option>
                {availableCategories.map(cat => (
                  <option key={cat} value={cat}>{cat}</option>
                ))}
              </select>
              <button 
                onClick={() => removeSplitLine(index)} 
                disabled={splits.length <= 2}
                style={{backgroundColor: '#8b0000', color: 'white', padding: '0.5rem', border: 'none', borderRadius: '4px', cursor: 'pointer', opacity: splits.length <= 2 ? 0.5 : 1}}
              >
                X
              </button>
            </div>
          ))}
        </div>
        
        <button onClick={addSplitLine} style={{marginTop: '1rem', width: 'auto', alignSelf: 'flex-start'}}>
          + Adicionar Linha
        </button>

        {/* Rodapé de Totais */}
        <div style={{
          marginTop: '1.5rem', 
          paddingTop: '1rem', 
          borderTop: '1px solid var(--cor-borda)',
          textAlign: 'right'
        }}>
          <h4>Total Dividido: {formatarMoeda(totalDividido)}</h4>
          <h4 style={{color: Math.abs(restante) > 0.01 ? 'var(--cor-erro-vermelho)' : 'var(--cor-sucesso-verde)'}}>
            Restante: {formatarMoeda(restante)}
          </h4>
        </div>
        
        {error && <div className="error-message" style={{marginTop: '1rem'}}>{error}</div>}

        <button 
          onClick={handleSubmitSplit} 
          disabled={isLoading || Math.abs(restante) > 0.01}
          style={{marginTop: '1rem', width: '100%'}}
        >
          {isLoading ? 'Salvando Divisão...' : 'Confirmar Divisão'}
        </button>
      </div>
    </div>
  );
};
// --- [FIM DO NOVO COMPONENTE] ---


// ... (Componente OnboardingBanner permanece 100% igual)
const OnboardingBanner = () => {
  return (
    <div style={{
      backgroundColor: 'var(--cor-lucro-fundo)', 
      border: '2px solid var(--cor-primaria-verde)', 
      borderRadius: '8px',
      padding: '1.5rem 2rem',
      margin: '1rem 0 2rem 0',
      textAlign: 'center'
    }}>
      <h3 style={{marginTop: 0, color: 'var(--cor-texto-principal)', fontSize: '1.4rem'}}>
        🚀 Quase lá! Desbloqueie sua análise estratégica.
      </h3>
      <p style={{color: 'var(--cor-texto-claro)', fontSize: '1rem', lineHeight: 1.6}}>
        Notamos que você já tem transações, mas seus custos ainda não foram classificados.
        <br/>
        Para calcular seu <strong>Ponto de Equilíbrio</strong> e separar seu <strong>Lucro Pessoal vs. Empresarial</strong>, basta dar o próximo passo.
      </p>
      <Link to="/app/configuracoes" className="cta-button" style={{textDecoration: 'none', marginTop: '1rem', display: 'inline-block', fontSize: '1rem', padding: '12px 24px'}}>
        Configurar Tipos de Categoria
      </Link>
    </div>
  );
};


// ====================================================================
// 3. O Componente "Pai" (DashboardComponent)
// ====================================================================
function DashboardComponent({ onReset }) { 
  // ... (useState's de sempre)
  const [analysisData, setAnalysisData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedPeriod, setSelectedPeriod] = useState('this_month');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalContent, setModalContent] = useState({ transactions: [], category: '' });
  const [isReportLoading, setIsReportLoading] = useState(false);
  const [categorizationError, setCategorizationError] = useState(null);
  const [pendingCategorizations, setPendingCategorizations] = useState({});

  // --- [NOVOS V5.5] States para o "Bisturi" ---
  const [isSplitModalOpen, setIsSplitModalOpen] = useState(false);
  const [transactionToSplit, setTransactionToSplit] = useState(null);
  // --- [FIM DA MUDANÇA] ---

  useEffect(() => {
    // ... (useEffect permanece 100% igual)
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
                if (transacao.suggestedCategory) {
                    initialSuggestions[transacao.Entidade] = transacao.suggestedCategory;
                }
            });
            setPendingCategorizations(initialSuggestions);
        }
      } catch (err) {
        setError(err.message);
        toast.error(err.message);
      } finally {
        setIsLoading(false);
      }
    };
    fetchDashboardData();
  }, [selectedPeriod, categoryFilter]); 

  // --- [NOVAS FUNÇÕES V5.5] Para controlar o "Bisturi" ---
  
  const handleOpenSplitModal = (transaction) => {
    setTransactionToSplit(transaction);
    setIsModalOpen(false);
    setIsSplitModalOpen(true);
  };

  const handleSplitSuccess = () => {
    setIsSplitModalOpen(false);
    setTransactionToSplit(null);
    toast.success("Transação dividida! Atualizando o dashboard...");
    
    if (selectedPeriod === 'this_month') {
        setSelectedPeriod('this_month_refresh'); 
        setTimeout(() => setSelectedPeriod('this_month'), 0);
    } else {
        setSelectedPeriod('this_month');
    }
  };
  // --- [FIM DAS NOVAS FUNÇÕES] ---

  // ... (Funções handle originais)
  const handleBarClick = (categoryName) => {
    if (!analysisData || !analysisData.analise || !analysisData.analise.rawTransactions) {
      toast.warn("Dados de transação não estão disponíveis para detalhamento.");
      return;
    }
    // [CORREÇÃO] Pega as transações de 'rawTransactions' (do DB)
    const transactionsForCategory = analysisData.analise.rawTransactions.filter(t => {
      if (categoryName === 'Não Categorizado') {
        return !t.category; // <--- Corrigido para 'category' (minúsculo, do DB)
      }
      return t.category === categoryName; // <--- Corrigido para 'category' (minúsculo, do DB)
    });
    setModalContent({
      transactions: transactionsForCategory,
      category: categoryName
    });
    setIsModalOpen(true); 
  };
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
              body: JSON.stringify({ period: selectedPeriod }) 
          });
          const data = await response.json();
          if (!response.ok) {
              toast.error(data.msg || "Erro ao gerar relatório.");
              throw new Error(data.msg || "Erro ao gerar relatório.");
          }
          const reportText = data.report_text;
          const blob = new Blob([reportText], { type: 'text/plain;charset=utf-8' });
          const url = URL.createObjectURL(blob);
          const link = document.createElement('a');
          const fileName = `Relatorio_Financeiro_LeadPym_${selectedPeriod}_${new Date().toLocaleDateString('pt-BR').replace(/\//g, '-')}.md`;
          link.href = url;
          link.download = fileName; 
          document.body.appendChild(link);
          link.click();
          document.body.removeChild(link);
          URL.revokeObjectURL(url); 
          toast.success("Relatório gerado e download iniciado com sucesso!");
      } catch (err) {
          console.error(err);
      } finally {
          setIsReportLoading(false);
      }
  };
    
  if (isLoading) return <div className="card"><h2>Carregando sua análise...</h2></div>;
  if (error) return <div className="card error-message"><h2>Erro ao carregar dados</h2><p>{error}</p></div>;
  
  if (!analysisData || !analysisData.analise) {
    return (
      <div className="card">
        <h2>Nenhuma transação encontrada</h2>
        <p>Não há dados para o período selecionado. Tente fazer um upload.</p>
        <button onClick={onReset}>Analisar Novo Arquivo</button>
      </div>
    );
  }

  const { analise, avisos, availableCategories } = analysisData;
  const hasUncategorized = analise.transacoesNaoCategorizadas && analise.transacoesNaoCategorizadas.length > 0;
  const isConfigurado = (analise.kpis.custosFixos.current !== 0 || analise.kpis.custosPessoais.current !== 0);
  const needsConfiguration = analise.kpis.custosFixos.current === 0 &&
                           analise.kpis.custosVariaveis.current === 0 &&
                           analise.kpis.custosPessoais.current === 0 &&
                           analise.kpis.receitaTotal.current > 0;
  const isButtonLoading = isReportLoading;
  const canGenerateReport = !hasUncategorized && isConfigurado && !isButtonLoading;

  // ====================================================================
  // --- [RENDER PRINCIPAL] ---
  // ====================================================================
  return (
    <div className="card" style={{ minWidth: '800px', maxWidth: '1200px', width: '100%' }}>
      
      {/* --- [ATUALIZADO V5.5] Passa a nova prop onOpenSplitModal --- */}
      <TransactionModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        transactions={modalContent.transactions}
        category={modalContent.category}
        onOpenSplitModal={handleOpenSplitModal} // <-- PROP ADICIONADA
      />
      
      {/* --- [NOVO V5.5] Renderiza o modal "Bisturi" (ele fica escondido) --- */}
      <SplitTransactionModal
        isOpen={isSplitModalOpen}
        onClose={() => setIsSplitModalOpen(false)}
        transaction={transactionToSplit}
        onSplitSuccess={handleSplitSuccess}
        availableCategories={availableCategories} // Passa as categorias
      />
      {/* --- [FIM DAS MUDANÇAS] --- */}


      {/* Filtros e Logo (sem alterações) */}
      <div style={{
        marginBottom: '1rem',
        display: 'flex',
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center'
        }}>
          <div className="filter-group" style={{display: 'flex', gap: '1rem', alignItems: 'center'}}>
            <label htmlFor="category-filter">Filtrar por Categoria:</label>
            <select
              id="category-filter"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              style={{
                backgroundColor: '#333', color: '#fff', border: '1px solid #555',
                borderRadius: '4px', padding: '0.5rem'
              }}
            >
              <option value="all">Todas as Categorias</option>
              {availableCategories && availableCategories.map(cat => (
                <option key={cat} value={cat}>{cat}</option>
              ))}
            </select>
          </div>
          <div style={{display: 'flex', gap: '1rem', alignItems: 'center'}}>
            <label>Período: </label>
            <select 
              value={selectedPeriod} 
              onChange={(e) => setSelectedPeriod(e.target.value)}
              style={{
                backgroundColor: '#333', color: '#fff', border: '1px solid #555',
                borderRadius: '4px', padding: '0.5rem'
              }}
            >
              <option value="this_month">Este Mês</option>
              <option value="last_month">Mês Passado</option>
              <option value="last_90_days">Últimos 90 Dias</option>
            </select>
            <Link 
              to="/app/dre" 
              className="cta-button-secondary"
              style={{
                textDecoration: 'none',
                padding: '0.5rem 1rem',
                backgroundColor: 'var(--cor-primaria-azul)',
                color: 'white',
                borderRadius: '4px',
                fontWeight: '500'
              }}
            >
              Ver Relatório DRE
            </Link>
          </div>
      </div>
      
      {/* ... (Resto do seu JSX permanece 100% igual) ... */}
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
      <>
        {needsConfiguration && <OnboardingBanner />}
        {analise.alertasVariacao && analise.alertasVariacao.length > 0 && (
          <div style={{ textAlign: 'left', border: '1px solid #4a47fd71', padding: '1rem', borderRadius: '8px', marginBottom: '2rem' }}>
            <h3>💡 Insights e Alertas Proativos</h3>
            <ul>{renderAlertasList(analise.alertasVariacao)}</ul>
          </div>
        )}
        <h2>Dashboard de Análise</h2>
        <h3 style={{textAlign: 'left', marginTop: '2rem', color: 'var(--cor-primaria-verde)'}}>Visão Empresarial (O Negócio)</h3>
        <div style={{ display: 'flex', justifyContent: 'space-around', margin: '1rem 0', gap: '1rem' }}>
          <KpiCard 
            title="Receita Total" 
            kpiData={analise.kpis.receitaTotal} 
            type="receita"
            description="Total de receita gerada pelo negócio."
          />
          <KpiCard 
            title="Despesa Operacional" 
            kpiData={analise.kpis.despesaOperacional} 
            type="despesaOperacional"
            description="Total de Custos Fixos + Custos Variáveis. (Não inclui suas despesas pessoais)"
          />
          <KpiCard 
            title="Lucro Operacional" 
            kpiData={analise.kpis.lucroOperacional} 
            type="lucroOperacional"
            description="O lucro real do seu NEGÓCIO (Receita - Despesa Operacional). É aqui que você vê se a empresa é saudável."
          />
        </div>
        <h3 style={{textAlign: 'left', marginTop: '2rem', color: 'var(--cor-primaria-azul)'}}>Visão do Consultor (O Diagnóstico)</h3>
        <div style={{ display: 'flex', justifyContent: 'space-around', margin: '1rem 0', gap: '1rem' }}>
          <KpiCard 
            title="Retiradas Pessoais" 
            kpiData={analise.kpis.custosPessoais} 
            type="custosPessoais" 
            description="Total que você (sócio) retirou da empresa para gastos pessoais."
          />
          <KpiCard 
            title="Lucro Líquido (Final)" 
            kpiData={analise.kpis.lucroLiquido} 
            type="lucro"
            description="O resultado final em conta (Lucro Operacional - Retiradas Pessoais)."
          />
          <KpiCard 
            title="Ponto de Equilíbrio" 
            kpiData={analise.kpis.pontoDeEquilibrio} 
            type="breakeven" 
            unit="currency"
            description="O faturamento mínimo que seu NEGÓCIO precisa para pagar os custos operacionais (Fixos e Variáveis)."
          />
        </div>
         <div style={{ display: 'flex', justifyContent: 'space-around', margin: '1rem 0', gap: '1rem' }}>
          <KpiCard 
            title="% Margem Contrib." 
            kpiData={analise.kpis.percentMargemContribuicao} 
            type="margem" 
            unit="percent"
            description="O percentual de cada venda que sobra após subtrair os custos variáveis. É o 'fôlego' da sua empresa."
          />
           <KpiCard 
            title="Ticket Médio" 
            kpiData={analise.kpis.ticketMedio} 
            type="ticket" 
            unit="currency"
            description="O valor médio que cada cliente gasta por transação de venda."
          />
           <KpiCard 
            title="% Margem Líquida" 
            kpiData={analise.kpis.percentMargemLiquida} 
            type="percentMargemLiquida" 
            unit="percent"
            description="O seu lucro líquido final como uma porcentagem da receita. (Lucro Líquido / Receita Total)"
          />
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
            <HorizontalBarChart data={analise.topFornecedores} onBarClick={handleBarClick} nameKey="name" dataKey="valor" fillColor="#f0ad4e" />
          </div>
        </div>
        <hr />
        <div style={{ display: 'flex', justifyContent: 'space-around', textAlign: 'left', width: '100%' }}>
          <div className="dashboard-section-black" style={{ width: '100%' }}>
            <h3>Top 5 Clientes / Fontes de Receita</h3>
            <ul>{renderRankingList(analise.topClientes)}</ul>
          </div>
        </div>
        <hr />
        <div style={{ textAlign: 'left', marginTop: '2rem' }}>
          <h3>Composição dos Custos Fixos</h3>
          <p>Categorias que você definiu como 'Custo Fixo' na página de Configurações.</p>
          <div style={{ textAlign: 'right', fontWeight: 'bold', marginTop: '1rem', fontSize: '1.2rem' }}>
            Total de Custos Fixos: {formatarMoeda(analise.kpis.custosFixos.current)}
          </div>
          <HorizontalBarChart data={analise.rankingCustosFixos} nameKey="name" dataKey="valor" fillColor="#8884d8" />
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
                    key={transacao.Entidade}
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
                  <li className={!hasUncategorized ? 'complete' : ''}>
                      {hasUncategorized ? '❌' : '✅'} Categorize as transações pendentes.
                  </li>
                  <li className={isConfigurado ? 'complete' : ''}>
                      {isConfigurado ? '✅' : '❌'} Configure os Tipos de Categoria (na página "Configurações").
                  </li>
              </ul>
          </div>
        )}
      </div>
    </div>
  );
}

export default DashboardComponent;