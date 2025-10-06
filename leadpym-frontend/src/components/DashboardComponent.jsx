// src/components/DashboardComponent.jsx - VERSÃO COM O DESIGN ANTIGO DOS ALERTAS
import React, { useState } from 'react';
import HorizontalBarChart from './HorizontalBarChart';
import LineChartComponent from './LineChartComponent';

// --- Funções Auxiliares ---

const formatarMoeda = (valor) => {
  if (typeof valor !== 'number') { return 'R$ 0,00'; }
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

const renderRankingList = (rankingData) => {
  if (!rankingData || rankingData.length === 0) { return <li>Nenhuma informação encontrada.</li>; }
  return rankingData.map(([item, valor]) => ( <li key={item}>{item}: {formatarMoeda(valor)}</li> ));
};

// MUDANÇA #1: Voltamos para a função que você preferiu, que cria <li>
const renderAlertasList = (alertas) => {
  if (!alertas || alertas.length === 0) {
    return <li>Nenhum insight de variação encontrado.</li>;
  }
  return alertas.map((alerta, index) => {
    const isWarning = alerta.includes('⚠️');
    return <li key={index} style={{ color: isWarning ? '#d9534f' : '#5cb85c', fontWeight: 'bold' }}>{alerta}</li>;
  });
};

// --- Componente para a Linha de Categorização ---
const CategoriaLinha = ({ transacao, onSave }) => {
  // ... (Este componente continua o mesmo, sem alterações)
  const [categoriaSelecionada, setCategoriaSelecionada] = useState('');
  const categoriasDisponiveis = ["Vendas", "Fornecedores", "Impostos", "Recursos Humanos", "Operacional", "Marketing", "Assinaturas", "Outras Despesas"];

  const handleSalvar = async () => {
    if (!categoriaSelecionada) {
      alert('Por favor, selecione uma categoria.');
      return;
    }
    const regra = { entidade: transacao.Entidade, categoria: categoriaSelecionada };
    try {
      const response = await fetch('http://127.0.0.1:5000/salvar-regras', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(regra),
      });
      if (!response.ok) throw new Error('Falha ao salvar no servidor.');
      alert(`Regra salva: '${transacao.Entidade}' agora é '${categoriaSelecionada}'. Na próxima importação, será automático!`);
      onSave(transacao.Entidade);
    } catch (error) {
      alert('Erro ao salvar a regra.');
      console.error("Erro detalhado ao salvar a regra:", error);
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
        <button onClick={handleSalvar} style={{ marginLeft: '8px', padding: '0.3em 0.6em', fontSize: '0.8em' }}>Salvar</button>
      </div>
    </div>
  );
};

// --- Componente Principal do Dashboard ---
function DashboardComponent({ data, onReset }) {
  const { analise, avisos } = data;
  const [unCategorized, setUnCategorized] = useState(analise?.transacoesNaoCategorizadas || []);

  const handleRuleSaved = (entidadeSalva) => {
    setUnCategorized(current => current.filter(t => t.Entidade !== entidadeSalva));
  };
  
  const calcularTotalAssinaturas = (assinaturas) => {
    if (!assinaturas || assinaturas.length === 0) return 0;
    return assinaturas.reduce((total, [, valor]) => total + valor, 0);
  };

  return (
    <div className="card" style={{minWidth: '800px'}}>
      {avisos && avisos.length > 0 && (
         <div style={{ textAlign: 'left', background: '#f8f9fa', border: '1px solid #dee2e6', padding: '1rem', borderRadius: '8px', marginBottom: '2rem' }}>
           <h4>Relatório de Importação:</h4>
           <ul style={{ maxHeight: '100px', overflowY: 'auto' }}>
             {avisos.map((aviso, index) => (<li key={index}>{aviso}</li>))}
           </ul>
         </div>
      )}

      {!analise ? (
        <div><h2>Falha na Análise</h2><p>Não foi possível gerar o dashboard.</p></div>
      ) : (
        <>
          {/* MUDANÇA #2: Voltamos a usar a "caixa amarela" com a lista <ul> */}
          {analise.alertasVariacao && analise.alertasVariacao.length > 0 && (
            <div style={{ textAlign: 'left', background: '#fffbeb', border: '1px solid #f1de7fff', padding: '1rem', borderRadius: '8px', marginBottom: '2rem' }}>
              <h3>💡 Insights e Alertas Proativos</h3>
              <ul>{renderAlertasList(analise.alertasVariacao)}</ul>
            </div>
          )}
        
          <h2>Dashboard de Análise</h2>
          {/* (O resto do dashboard permanece exatamente igual) */}
          <div style={{ display: 'flex', justifyContent: 'space-around', margin: '2rem 0' }}>
            <div><h3>Receita Total</h3><p style={{ color: 'green', fontSize: '1.5rem' }}>{formatarMoeda(analise.kpis.receitaTotal)}</p></div>
            <div><h3>Despesa Total</h3><p style={{ color: 'red', fontSize: '1.5rem' }}>{formatarMoeda(analise.kpis.despesaTotal)}</p></div>
            <div><h3>Lucro Líquido</h3><p style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{formatarMoeda(analise.kpis.lucroLiquido)}</p></div>
          </div>
          <hr />
          
          <div style={{ display: 'flex', justifyContent: 'space-around', textAlign: 'left', width: '100%' }}>
            <div style={{width: '48%'}}><h3>Ranking de Despesas (Categoria)</h3><HorizontalBarChart data={analise.rankingDespesas} nameKey="name" dataKey="valor" fillColor="#d9534f"/></div>
            <div style={{width: '48%'}}><h3>Top 5 Fornecedores</h3><HorizontalBarChart data={analise.topFornecedores} nameKey="name" dataKey="valor" fillColor="#f0ad4e"/></div>
          </div>
          <hr />
          <div style={{ display: 'flex', justifyContent: 'space-around', textAlign: 'left' }}>
            <div><h3>Lucratividade por Produto</h3><ul>{renderRankingList(analise.lucratividadePorProduto)}</ul></div>
            <div><h3>Top 5 Clientes</h3><ul>{renderRankingList(analise.topClientes)}</ul></div>
          </div>
          <hr />

          <div style={{ textAlign: 'left', width: '100%', marginBottom: '2rem' }}>
              <h3>Visão Geral do Fluxo de Caixa Diário</h3>
              <LineChartComponent data={analise.fluxoCaixaDiario} />
          </div>

          <hr />

          <div style={{ textAlign: 'left', marginTop: '2rem' }}>
            <h3>Detecção de Assinaturas</h3>
            <p>Despesas recorrentes identificadas com base no seu extrato.</p>
            <ul>{renderRankingList(analise.assinaturas)}</ul>
            <div style={{ textAlign: 'right', fontWeight: 'bold', marginTop: '1rem' }}>Custo Mensal Estimado: {formatarMoeda(calcularTotalAssinaturas(analise.assinaturas))}</div>
          </div>

          {unCategorized && unCategorized.length > 0 && (
            <>
              <hr />
              <div style={{ textAlign: 'left', marginTop: '2rem' }}>
                <h3>Ensine o LeadPym (Transações para Categorizar)</h3>
                <p>Categorize as entidades abaixo e o sistema aprenderá para as próximas importações.</p>
                <div style={{ maxHeight: '300px', overflowY: 'auto', border: '1px solid #ddd', borderRadius: '8px' }}>
                  {unCategorized.map((transacao, index) => (
                    <CategoriaLinha key={index} transacao={transacao} onSave={handleRuleSaved} />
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