// src/components/HorizontalBarChart.jsx - VERSÃO COM EIXO X VISÍVEL
import React from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';

// (A função de formatar para o tooltip continua a mesma)
const formatarMoedaTooltip = (valor) => {
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

// NOVA FUNÇÃO: Para formatar os números do Eixo X de forma abreviada (ex: 15000 -> 15k)
const formatarTickEixoX = (valor) => {
  if (valor >= 1000) {
    return `${(valor / 1000).toLocaleString('pt-BR')}k`;
  }
  return valor;
};


const HorizontalBarChart = ({ data, dataKey, nameKey, fillColor }) => {
  if (!Array.isArray(data) || data.length === 0) {
        return <p style={{ textAlign: 'center', color: '#888', marginTop: '20px' }}>Nenhum dado para exibir.</p>;
    }
  const chartData = data.map(([name, value]) => ({
    [nameKey]: name,
    [dataKey]: value,
  }));

  const reversedData = [...chartData].reverse();

  return (
    <div style={{ width: '100%', height: 250 }}>
      <ResponsiveContainer>
        <BarChart
          layout="vertical"
          data={reversedData}
          margin={{ top: 5, right: 30, left: 5, bottom: 5 }}
        >
          {/* MUDANÇA: Agora mostramos as linhas de grade verticais */}
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255, 255, 255, 0.2)" vertical={true} horizontal={false} />
          
          {/* MUDANÇA: O Eixo X agora está visível e formatado */}
          <XAxis 
            type="number" 
            tickFormatter={formatarTickEixoX} 
            tick={{ fill: 'var(--cor-texto-claro)', fontSize: 12 }}
            axisLine={false}
          />

          <YAxis 
            type="category" 
            dataKey={nameKey} 
            width={120} 
            tick={{ fill: 'var(--cor-texto-claro)', fontSize: 12 }} 
            axisLine={false} 
            tickLine={false}
          />
          <Tooltip
            cursor={{ fill: 'rgba(240, 242, 245, 0.5)' }}
            formatter={(value) => formatarMoedaTooltip(value)}
          />
          <Bar dataKey={dataKey} fill={fillColor} barSize={20} radius={[0, 5, 5, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

export default HorizontalBarChart;