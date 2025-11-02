// src/components/LineChartComponent.jsx
import React from 'react';
// --- [NOVO] Importa a 'Legend' ---
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from 'recharts';

const formatarMoedaTooltip = (valor) => {
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

const formatarTickEixoY = (valor) => {
  if (valor >= 1000) return `${(valor / 1000).toFixed(0)}k`;
  if (valor <= -1000) return `${(valor / 1000).toFixed(0)}k`;
  return valor;
};

const LineChartComponent = ({ data }) => {
  // Verifica se há dados de projeção para decidir se mostra a linha
  const hasProjecao = data.some(d => d.saldo_projetado !== undefined);

  return (
    <div style={{ width: '100%', height: 300 }}>
      <ResponsiveContainer>
        <LineChart
          data={data}
          margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255, 255, 255, 0.2)" />
          <XAxis dataKey="data" tick={{ fill: 'var(--cor-texto-claro)', fontSize: 12 }} />
          <YAxis tickFormatter={formatarTickEixoY} tick={{ fill: 'var(--cor-texto-claro)', fontSize: 12 }} />
          
          {/* O Tooltip agora mostrará "Saldo" e "Projeção" se ambos existirem */}
          <Tooltip 
            formatter={(value, name) => [formatarMoedaTooltip(value), name]} 
            contentStyle={{ backgroundColor: 'rgba(30, 30, 30, 0.8)', border: 'none' }}
            itemStyle={{ color: '#fff' }}
          />
          
          {/* --- [NOVO] Adiciona a Legenda --- */}
          <Legend />

          {/* Linha 1: Saldo Real (Sólida) */}
          <Line 
            type="monotone" 
            dataKey="saldo" 
            name="Saldo Real"  // <-- Nome para a legenda
            stroke="#8884d8" 
            strokeWidth={3} 
            dot={{ r: 4 }} 
            activeDot={{ r: 8 }} 
            connectNulls={false} // Não conecta se houver buracos no 'saldo'
          />
          
          {/* --- [NOVO] Linha 2: Saldo Projetado (Pontilhada) --- */}
          {hasProjecao && (
            <Line 
              type="monotone" 
              dataKey="saldo_projetado" 
              name="Projeção" // <-- Nome para a legenda
              stroke="#82ca9d" 
              strokeWidth={3}
              strokeDasharray="5 5" // <-- A mágica da linha pontilhada
              dot={false} // Sem pontos na projeção
              activeDot={{ r: 6 }}
            />
          )}

        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

export default LineChartComponent;
