import HorizontalBarChart from './HorizontalBarChart';
import LineChartComponent from './LineChartComponent';
import LucratividadeProduto from './LucratividadeProduto';
import React, { useState } from 'react';

const CategoriaLinha = ({ transacao, onSaveRule }) => {
  const [categoriaSelecionada, setCategoriaSelecionada] = useState('');
  const categoriasDisponiveis = ["Vendas", "Fornecedores", "Impostos", "Recursos Humanos", "Operacional", "Marketing", "Assinaturas", "Outras Despesas"];

  // Função interna que apenas chama a função do Pai com os dados corretos
  const handleSalvarClick = () => {
    if (categoriaSelecionada) {
      onSaveRule(transacao.Entidade, categoriaSelecionada);
    }
  };

  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px', borderBottom: '1px solid #eee' }}>
      <span title={transacao.Descrição || `${transacao.lançamento} - ${transacao.detalhes}`}>
        {transacao.Entidade} ({formatarMoeda(transacao.Valor)})
      </span>
      <div>
        <select value={categoriaSelecionada} onChange={(e) => setCategoriaSelecionada(e.target.value)}>
          <option value="">Selecione...</option>
          {categoriasDisponiveis.map(cat => <option key={cat} value={cat}>{cat}</option>)}
        </select>
        <button onClick={handleSalvarClick} disabled={!categoriaSelecionada} style={{ marginLeft: '8px', padding: '0.3em 0.6em', fontSize: '0.8em' }}>Salvar</button>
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

  const { analise, avisos } = data;

  // VERSÃO FINAL E SEGURA - AGORA NO LUGAR CERTO!
  const handleSaveRule = async (entidade, categoria) => {
    const token = localStorage.getItem('authToken');
    setCategorizationError(null);

    try {
      const response = await fetch('http://127.0.0.1:5000/salvar-regras', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ entidade, categoria })
      });

      const responseData = await response.json();
      if (!response.ok) throw new Error(responseData.msg || 'Falha ao salvar a regra.');

      // Atualiza o estado para remover a transação da lista
      setData(prevData => ({
        ...prevData,
        analise: {
          ...prevData.analise,
          // CORREÇÃO: Usando o mesmo nome do JSX
          transacoesNaoCategorizadas: prevData.analise.transacoesNaoCategorizadas.filter(
            t => t.Entidade !== entidade
          )
        }
      }));

    } catch (error) {
      console.error("Erro ao salvar regra:", error);
      setCategorizationError(error.message);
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
                <CategoriaLinha 
                  key={index} 
                  transacao={transacao} 
                  onSaveRule={handleSaveRule} // <-- A PRANCHETA FOI ENTREGUE!
                />
              ))}
            </div>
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