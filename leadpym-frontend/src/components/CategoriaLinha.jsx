// Em: frontend/src/components/CategoriaLinha.jsx

import React, { useState } from 'react';

// O "formatarMoeda" é útil aqui também, pode importá-lo ou copiá-lo
const formatarMoeda = (valor) => {
    if (typeof valor !== 'number') return 'R$ 0,00';
    return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

function CategoriaLinha({ transacao, availableCategories, onCategoryChange }) {
    // O estado 'selectedCategory' começa com a sugestão da IA (se existir)
    // ou vazio se não houver sugestão.
    const [selectedCategory, setSelectedCategory] = useState(transacao.suggestedCategory || '');

    // Esta função avisa o componente "pai" (Dashboard) sempre que o dropdown é alterado.
    const handleChange = (e) => {
        const novaCategoria = e.target.value;
        setSelectedCategory(novaCategoria);
        // Chama a função do Dashboard, passando a Entidade e a nova Categoria
        onCategoryChange(transacao.Entidade, novaCategoria); 
    };

    return (
        <div className="categoria-linha">
            <span className="categoria-entidade">{transacao.Entidade}</span>
            <span className="categoria-valor">{formatarMoeda(transacao.Valor)}</span>
            <span className="categoria-descricao">{transacao.Descrição.substring(0, 50)}...</span>
            <div className="categoria-select-wrapper">
                {/* Se a IA sugeriu algo, mostramos um pequeno ícone "✨" */}
                {transacao.suggestedCategory && <span className="ia-sugestao-icone" title="Sugestão da IA">✨</span>}
                <select
                    value={selectedCategory}
                    onChange={handleChange}
                    className="categoria-select"
                >
                    <option value="">Selecione...</option>
                    {/* Popula o dropdown com as categorias que o próprio usuário já usa */}
                    {availableCategories.map(cat => (
                        <option key={cat} value={cat}>{cat}</option>
                    ))}
                    {/* Adiciona uma opção de fallback caso a sugestão não esteja na lista */}
                    {transacao.suggestedCategory && !availableCategories.includes(transacao.suggestedCategory) && (
                        <option key={transacao.suggestedCategory} value={transacao.suggestedCategory}>
                            {transacao.suggestedCategory}
                        </option>
                    )}
                </select>
            </div>
        </div>
    );
}

export default CategoriaLinha;