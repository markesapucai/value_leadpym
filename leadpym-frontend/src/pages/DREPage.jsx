import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { toast } from 'react-toastify';

// Função auxiliar para formatar moeda
const formatarMoeda = (valor) => {
    if (typeof valor !== 'number') return 'R$ 0,00';
    return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

// --- [ATUALIZADO V5.5] Componente de Linha do DRE ---
// Agora mostra 4 colunas: Descrição, Orçado, Realizado, e Diferença
const DreRow = ({
    label,
    realizado, // Valor Atual
    orcado,   // Valor do Orçamento (pode ser null ou undefined)
    baseValue, // Receita Total (para A.V.)
    isPositive = false,
    isIndented = false,
    isBold = false,
    isTotal = false
}) => {

    // 1. Análise Vertical (Realizado / Receita Total)
    // eslint-disable-next-line no-unused-vars
    const percentAV = (baseValue && baseValue !== 0) ? (realizado / baseValue) * 100 : 0;

    // 2. Análise Horizontal (Realizado - Orçado)
    let diferenca = null;
    let difColor = 'var(--cor-texto-claro)';

    // Só calcula a diferença se o 'orcado' foi definido (não é null/undefined)
    if (orcado !== null && orcado !== undefined) {
        diferenca = realizado - orcado;

        // Lógica de cor:
        // Se for Receita (isPositive), uma diferença positiva (ganhou a mais) é BOA (Verde)
        // Se for Despesa (!isPositive), uma diferença positiva (gastou a mais) é RUIM (Vermelha)
        const isDifGood = isPositive ? (diferenca >= 0) : (diferenca <= 0);
        difColor = isDifGood ? 'var(--cor-sucesso-verde)' : 'var(--cor-erro-vermelho)';
    }

    // Cor do valor Realizado
    let realColor = 'var(--cor-texto-claro)';
    if (isPositive) realColor = 'var(--cor-sucesso-verde)';
    else if (realizado < 0) realColor = 'var(--cor-erro-vermelho)';

    const style = {
        padding: '0.75rem 1rem',
        borderBottom: '1px solid var(--cor-borda-leve)',
        display: 'grid', // <-- MUDANÇA PARA GRID
        // Colunas: Descrição | Orçado | Realizado | Diferença
        gridTemplateColumns: '2.5fr 1.5fr 1.5fr 1.5fr',
        alignItems: 'center',
        fontWeight: isBold ? '700' : '400',
        backgroundColor: isTotal ? 'rgba(255, 255, 255, 0.03)' : 'transparent'
    };

    const cellStyleRight = { textAlign: 'right' };

    return (
        <div style={style}>
            {/* Coluna 1: Descrição */}
            <span style={{ paddingLeft: isIndented ? '1.5rem' : '0' }}>{label}</span>

            {/* Coluna 2: Orçado */}
            <span style={{ ...cellStyleRight, color: 'var(--cor-texto-claro)', opacity: 0.7 }}>
                {/* Mostra '---' se o orçamento não foi definido para este item */}
                {orcado !== null && orcado !== undefined ? formatarMoeda(orcado) : '---'}
            </span>

            {/* Coluna 3: Realizado */}
            <span style={{ ...cellStyleRight, color: realColor, fontWeight: '700' }}>
                {formatarMoeda(realizado)}
            </span>

            {/* Coluna 4: Diferença (Orçado vs Realizado) */}
            <span style={{ ...cellStyleRight, color: difColor, fontSize: '0.9rem' }}>
                {diferenca !== null ? formatarMoeda(diferenca) : '---'}
            </span>
        </div>
    );
};
// --- [FIM DA ATUALIZAÇÃO] ---


function DREPage() {
    const [analysisData, setAnalysisData] = useState(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);
    const [selectedPeriod, setSelectedPeriod] = useState('this_month');

    // Hook para buscar os dados (sem alterações)
    useEffect(() => {
        const fetchDashboardData = async () => {
            setIsLoading(true);
            setError(null);
            const token = localStorage.getItem('authToken');
            let url = `http://127.0.0.1:5000/api-dashboard-data?period=${selectedPeriod}`;

            try {
                const response = await fetch(url, { headers: { 'Authorization': `Bearer ${token}` } });
                const data = await response.json();
                if (!response.ok) throw new Error(data.msg || 'Falha ao buscar dados.');
                setAnalysisData(data);
            } catch (err) {
                setError(err.message);
                toast.error(err.message);
            } finally {
                setIsLoading(false);
            }
        };
        fetchDashboardData();
    }, [selectedPeriod]);

    // Renderiza o seletor de período (sem alterações)
    const renderPeriodSelector = () => (
        <div style={{ marginBottom: '1rem', textAlign: 'right' }}>
            <label style={{ color: 'var(--cor-texto-claro)', marginRight: '10px' }}>Período: </label>
            <select
                value={selectedPeriod}
                onChange={(e) => setSelectedPeriod(e.target.value)}
                style={{
                    backgroundColor: '#333',
                    color: '#fff',
                    border: '1px solid #555',
                    borderRadius: '4px',
                    padding: '0.5rem'
                }}
            >
                <option value="this_month">Este Mês</option>
                <option value="last_month">Mês Passado</option>
                <option value="last_90_days">Últimos 90 Dias</option>
            </select>
        </div>
    );

    // --- [ATUALIZADO V5.5] Renderiza o Relatório DRE ---
    const renderDRE = () => {
        if (isLoading) return <p>Carregando relatório...</p>;
        if (error) return <p style={{ color: 'red' }}>Erro: {error}</p>;
        if (!analysisData || !analysisData.analise || !analysisData.analise.kpis) {
            return <p>Nenhum dado de análise encontrado.</p>;
        }

        const kpis = analysisData.analise.kpis;
        // Pega o novo mapa de orçamento (enviado pelo o_script_universal)
        const orcamento = analysisData.analise.orcamento || {};
        const receitaTotal = kpis.receitaTotal.current;

        return (
            <div style={{ border: '1px solid var(--cor-borda)', borderRadius: '8px', overflow: 'hidden' }}>
                {/* Cabeçalho da Tabela */}
                <div style={{
                    padding: '0.75rem 1rem',
                    backgroundColor: 'var(--cor-card-padrao)',
                    display: 'grid', // <-- MUDANÇA PARA GRID
                    gridTemplateColumns: '2.5fr 1.5fr 1.5fr 1.5fr', // 4 Colunas
                    fontWeight: '700'
                }}>
                    <span>Descrição da Conta</span>
                    <span style={{ textAlign: 'right' }}>Orçado (R$)</span>
                    <span style={{ textAlign: 'right' }}>Realizado (R$)</span>
                    <span style={{ textAlign: 'right' }}>Diferença (R$)</span>
                </div>

                {/* Corpo do DRE */}
                <div>
                    <DreRow
                        label="(+) Receita Operacional Bruta"
                        realizado={receitaTotal}
                        orcado={orcamento.receitaTotal} // <-- [NOVO]
                        baseValue={receitaTotal}
                        isPositive={true}
                        isBold={true}
                    />
                    <DreRow
                        label="(-) Custos Variáveis"
                        realizado={kpis.custosVariaveis.current}
                        orcado={orcamento.custosVariaveis} // <-- [NOVO]
                        baseValue={receitaTotal}
                        isIndented={true}
                    />
                    <DreRow
                        label="(=) Margem de Contribuição"
                        realizado={kpis.margemContribuicao.current}
                        orcado={null} // Não orçamos isso, é um cálculo
                        baseValue={receitaTotal}
                        isPositive={kpis.margemContribuicao.current > 0}
                        isBold={true}
                        isTotal={true}
                    />
                    <DreRow
                        label="(-) Custos Fixos"
                        realizado={kpis.custosFixos.current}
                        orcado={orcamento.custosFixos} // <-- [NOVO]
                        baseValue={receitaTotal}
                        isIndented={true}
                    />
                    <DreRow
                        label="(=) Lucro Operacional (O Negócio)"
                        realizado={kpis.lucroOperacional.current}
                        orcado={null} // Não orçamos isso, é um cálculo
                        baseValue={receitaTotal}
                        isPositive={kpis.lucroOperacional.current > 0}
                        isBold={true}
                        isTotal={true}
                    />
                    <DreRow
                        label="(-) Despesas Pessoais (Retiradas)"
                        realizado={kpis.custosPessoais.current}
                        orcado={orcamento.custosPessoais} // <-- [NOVO]
                        baseValue={receitaTotal}
                        isIndented={true}
                    />
                    <DreRow
                        label="(=) Lucro Líquido (Final)"
                        realizado={kpis.lucroLiquido.current}
                        orcado={null} // Não orçamos isso, é um cálculo
                        baseValue={receitaTotal}
                        isPositive={kpis.lucroLiquido.current > 0}
                        isBold={true}
                        isTotal={true}
                    />
                </div>
            </div>
        );
    };
    // --- [FIM DA ATUALIZAÇÃO] ---

    return (
        <div className="card" style={{ width: '80%', maxWidth: '900px' }}>
            <Link
                to="/app"
                style={{
                    alignSelf: 'flex-start',
                    marginBottom: '1rem',
                    textDecoration: 'none',
                    color: 'var(--cor-primaria-verde)',
                    fontWeight: '500'
                }}>
                ← Voltar para o Dashboard
            </Link>

            <h2 style={{ marginTop: 0 }}>DRE Gerencial (Orçado vs. Realizado)</h2>
            <p style={{ color: 'var(--cor-texto-claro)', opacity: 0.9 }}>
                Acompanhe o seu **Plano** (Orçado) contra a **Realidade** (Realizado).
                Este é o principal relatório da sua assessoria mensal.
            </p>

            {renderPeriodSelector()}
            {renderDRE()}

        </div>
    );
}

export default DREPage;