import React from 'react';

function DashboardComponent({ data, onReset }) {
  const { kpis, rankingDespesas, lucratividadePorProduto } = data;

  return (
    <div className="card">
      <h2>Dashboard de Análise</h2>
      
      <div style={{ display: 'flex', justifyContent: 'space-around', margin: '2rem 0' }}>
        <div>
          <h3>Receita Total</h3>
          <p style={{ color: 'green', fontSize: '1.5rem' }}>R$ {kpis.receitaTotal.toFixed(2)}</p>
        </div>
        <div>
          <h3>Despesa Total</h3>
          <p style={{ color: 'red', fontSize: '1.5rem' }}>R$ {kpis.despesaTotal.toFixed(2)}</p>
        </div>
        <div>
          <h3>Lucro Líquido</h3>
          <p style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>R$ {kpis.lucroLiquido.toFixed(2)}</p>
        </div>
      </div>

      <hr />

      <h3>Ranking de Despesas</h3>
      <ul>
        {Object.entries(rankingDespesas).map(([categoria, valor]) => (
          <li key={categoria}>{categoria}: R$ {valor.toFixed(2)}</li>
        ))}
      </ul>

      <hr />

      <h3>Lucratividade por Produto/Serviço</h3>
       <ul>
        {Object.entries(lucratividadePorProduto).map(([produto, valor]) => (
          <li key={produto}>{produto}: R$ {valor.toFixed(2)}</li>
        ))}
      </ul>
      
      <button onClick={onReset} style={{marginTop: '2rem'}}>Analisar Novo Arquivo</button>
    </div>
  );
}

export default DashboardComponent;