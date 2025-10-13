// Em: src/components/LucratividadeProduto.jsx

import React from 'react';

// Componente para formatar valores como moeda brasileira
const formatCurrency = (value) => {
  if (typeof value !== 'number') {
    return 'R$ 0,00';
  }
  return value.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

const LucratividadeProduto = ({ data }) => {
  // Verifica se 'data' é um array e não está vazio
  if (!Array.isArray(data) || data.length === 0) {
    return (
      <div className="card">
        <h3>Receita por Produto/Serviço</h3>
        <p>Não há dados de receita suficientes para exibir a análise.</p>
      </div>
    );
  }

  // Encontra o valor máximo para calcular a porcentagem da barra de progresso
  const maxReceita = Math.max(...data.map(item => item[1]));

  return (
    <div className="card">
      <h3>🏆 Receita por Produto/Serviço</h3>
      <p style={{ marginTop: '-10px', fontSize: '0.9em', color: 'var(--cor-texto-secundario)' }}>
        Quais produtos mais geraram receita no período.
      </p>
      <div className="ranking-list" style={{ marginTop: '20px' }}>
        {data.map((item, index) => {
          const [produto, receita] = item;
          const barWidth = maxReceita > 0 ? (receita / maxReceita) * 100 : 0;

          return (
            <div className="ranking-item" key={index}>
              <span className="ranking-label" title={produto}>
                {index + 1}. {produto}
              </span>
              <div className="ranking-bar-container">
                <div 
                  className="ranking-bar" 
                  style={{ width: `${barWidth}%`, backgroundColor: 'var(--cor-primaria-verde)' }}
                ></div>
              </div>
              <span className="ranking-value">{formatCurrency(receita)}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default LucratividadeProduto;