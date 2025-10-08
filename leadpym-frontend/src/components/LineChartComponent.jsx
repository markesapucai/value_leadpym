// src/components/LineChartComponent.jsx
import React from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';

const formatarMoedaTooltip = (valor) => {
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

const formatarTickEixoY = (valor) => {
  if (valor >= 1000) return `${(valor / 1000).toFixed(0)}k`;
  return valor;
};

const LineChartComponent = ({ data }) => {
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
          <Tooltip formatter={(value) => formatarMoedaTooltip(value)} />
          <Line type="monotone" dataKey="saldo" stroke="#8884d8" strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 8 }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

export default LineChartComponent;