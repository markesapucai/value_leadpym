// DashboardComponent.jsx - VERSÃO FINAL COM FORMATAÇÃO E ORDENAÇÃO
import React from 'react';

// NOVA FUNÇÃO AUXILIAR para formatar os números
const formatarMoeda = (valor) => {
  if (typeof valor !== 'number') {
    return 'R$ 0,00';
  }
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

// Agora o componente recebe um Array (lista) e o renderiza
const renderRankingList = (rankingData) => {
  if (!rankingData || rankingData.length === 0) {
    return <li>Nenhuma informação encontrada.</li>;
  }
  // Agora rankingData é uma lista: [ ['Fornecedores', 40971.08], ['Impostos', 31772.03] ]
  return rankingData.map(([item, valor]) => (
    <li key={item}>{item}: {formatarMoeda(valor)}</li>
  ));
};


function DashboardComponent({ data, onReset }) {
  const { analise, avisos } = data;

  return (
    <div className="card">
      {/* ... (Seção de Avisos continua igual) ... */}
      {avisos && avisos.length > 0 && (
         <div style={{ textAlign: 'left', background: '#f8f9fa', padding: '1rem', borderRadius: '8px', marginBottom: '2rem' }}>
           <h4>Relatório de Importação:</h4>
           <ul>{avisos.map((aviso, index) => <li key={index}>{aviso}</li>)}</ul>
         </div>
      )}

      {!analise ? (
        <div><h2>Falha na Análise</h2><p>Não foi possível gerar o dashboard.</p></div>
      ) : (
        <>
          <h2>Dashboard de Análise</h2>
          {/* KPIs com a nova formatação */}
          <div style={{ display: 'flex', justifyContent: 'space-around', margin: '2rem 0' }}>
            <div><h3>Receita Total</h3><p style={{ color: 'green', fontSize: '1.5rem' }}>{formatarMoeda(analise.kpis.receitaTotal)}</p></div>
            <div><h3>Despesa Total</h3><p style={{ color: 'red', fontSize: '1.5rem' }}>{formatarMoeda(analise.kpis.despesaTotal)}</p></div>
            <div><h3>Lucro Líquido</h3><p style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{formatarMoeda(analise.kpis.lucroLiquido)}</p></div>
          </div>
          <hr />
          
          <div style={{ display: 'flex', justifyContent: 'space-around', textAlign: 'left' }}>
            <div>
              <h3>Ranking de Despesas (Categoria)</h3>
              {/* Usando a nova função de renderização */}
              <ul>{renderRankingList(analise.rankingDespesas)}</ul>
            </div>
            <div>
              <h3>Top 5 Fornecedores</h3>
              <ul>{renderRankingList(analise.topFornecedores)}</ul>
            </div>
          </div>

          <hr />

          <div style={{ display: 'flex', justifyContent: 'space-around', textAlign: 'left' }}>
            <div>
              <h3>Lucratividade por Produto</h3>
              <ul>{renderRankingList(analise.lucratividadePorProduto)}</ul>
            </div>
            <div>
              <h3>Top 5 Clientes</h3>
              <ul>{renderRankingList(analise.topClientes)}</ul>
            </div>
          </div>
        </>
      )}
      
      <button onClick={onReset} style={{marginTop: '2rem'}}>Analisar Novo Arquivo</button>
    </div>
  );
}

export default DashboardComponent;