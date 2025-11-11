import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { toast } from 'react-toastify';

// Função auxiliar para formatar moeda (copiada do Dashboard)
const formatarMoeda = (valor) => {
    if (typeof valor !== 'number') return 'R$ 0,00';
    return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

// --- [NOVO] Componente de Linha do DRE ---
const DreRow = ({ label, value, baseValue, isPositive = false, isIndented = false, isBold = false, isTotal = false }) => {
    // A 'baseValue' é a Receita Total (R$ 100)
    const percent = (baseValue && baseValue !== 0) ? (value / baseValue) * 100 : 0;

    let valueColor = 'var(--cor-texto-claro)';
    if (isPositive) {
        valueColor = 'var(--cor-sucesso-verde)';
    } else if (value < 0) {
        valueColor = 'var(--cor-erro-vermelho)';
    }

    const style = {
        padding: '0.75rem 1rem',
        borderBottom: '1px solid var(--cor-borda-leve)',
        display: 'flex',
        justifyContent: 'space-between',
        fontWeight: isBold ? '700' : '400',
        backgroundColor: isTotal ? 'rgba(255, 255, 255, 0.03)' : 'transparent'
    };

    return (
        <div style={style}>
            <span style={{ paddingLeft: isIndented ? '1.5rem' : '0' }}>{label}</span>
            <div style={{ textAlign: 'right' }}>
                <span style={{ color: valueColor, minWidth: '120px', display: 'inline-block', textAlign: 'right' }}>
                    {formatarMoeda(value)}
                </span>
                <span style={{ minWidth: '60px', display: 'inline-block', textAlign: 'right', color: 'var(--cor-texto-claro)', opacity: 0.7, fontSize: '0.9rem', paddingLeft: '1rem' }}>
                    {percent.toFixed(1)}%
                </span>
            </div>
        </div>
    );
};

// --- [NOVA PÁGINA] O Componente Principal do DRE ---
function DREPage() {
    const [analysisData, setAnalysisData] = useState(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);
    const [selectedPeriod, setSelectedPeriod] = useState('this_month');

    // Hook para buscar os dados (exatamente igual ao Dashboard)
    useEffect(() => {
        const fetchDashboardData = async () => {
            setIsLoading(true);
            setError(null);
            const token = localStorage.getItem('authToken');

            // Reutilizamos a mesma rota, pois ela já tem todos os dados
            let url = `http://127.0.0.1:5000/api/dashboard-data?period=${selectedPeriod}`;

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
    }, [selectedPeriod]); // Roda de novo se 'selectedPeriod' mudar

    // Renderiza o seletor de período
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

    // Renderiza o Relatório DRE
    const renderDRE = () => {
        if (isLoading) return <p>Carregando relatório...</p>;
        if (error) return <p style={{ color: 'red' }}>Erro: {error}</p>;
        if (!analysisData || !analysisData.analise || !analysisData.analise.kpis) {
            return <p>Nenhum dado de análise encontrado.</p>;
        }

        const kpis = analysisData.analise.kpis;
        const receitaTotal = kpis.receitaTotal.current;

        return (
            <div style={{ border: '1px solid var(--cor-borda)', borderRadius: '8px', overflow: 'hidden' }}>
                {/* Cabeçalho da Tabela */}
                <div style={{
                    padding: '0.75rem 1rem',
                    backgroundColor: 'var(--cor-card-padrao)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    fontWeight: '700'
                }}>
                    <span>Descrição da Conta</span>
                    <div style={{ textAlign: 'right' }}>
                        <span style={{ minWidth: '120px', display: 'inline-block', textAlign: 'right' }}>Valor (R$)</span>
                        <span style={{ minWidth: '60px', display: 'inline-block', textAlign: 'right', paddingLeft: '1rem' }}>A.V. (%)</span>
                    </div>
                </div>

                {/* Corpo do DRE */}
                <div>
                    <DreRow
                        label="(+) Receita Operacional Bruta"
                        value={receitaTotal}
                        baseValue={receitaTotal}
                        isPositive={true}
                        isBold={true}
                    />
                    <DreRow
                        label="(-) Custos Variáveis"
                        value={kpis.custosVariaveis.current}
                        baseValue={receitaTotal}
                        isIndented={true}
                    />
                    <DreRow
                        label="(=) Margem de Contribuição"
                        value={kpis.margemContribuicao.current}
                        baseValue={receitaTotal}
                        isPositive={kpis.margemContribuicao.current > 0}
                        isBold={true}
                        isTotal={true}
                    />
                    <DreRow
                        label="(-) Custos Fixos"
                        value={kpis.custosFixos.current}
                        baseValue={receitaTotal}
                        isIndented={true}
                    />
                    <DreRow
                        label="(=) Lucro Operacional (O Negócio)"
                        value={kpis.lucroOperacional.current}
                        baseValue={receitaTotal}
                        isPositive={kpis.lucroOperacional.current > 0}
                        isBold={true}
                        isTotal={true}
                    />
                    <DreRow
                        label="(-) Despesas Pessoais (Retiradas)"
                        value={kpis.custosPessoais.current}
                        baseValue={receitaTotal}
                        isIndented={true}
                    />
                    <DreRow
                        label="(=) Lucro Líquido (Final)"
                        value={kpis.lucroLiquido.current}
                        baseValue={receitaTotal}
                        isPositive={kpis.lucroLiquido.current > 0}
                        isBold={true}
                        isTotal={true}
                    />

                    {/* Linha Bônus: Margem Líquida (para conferência) */}
                    <DreRow
                        label="(%) Margem Líquida"
                        value={kpis.percentMargemLiquida.current}
                        baseValue={100} // O valor aqui é o próprio percentual
                        isPositive={kpis.percentMargemLiquida.current > 0}
                        isIndented={true}
                    />

                </div>
            </div>
        );
    };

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

            <h2 style={{ marginTop: 0 }}>DRE Gerencial (Demonstrativo de Resultados)</h2>
            <p style={{ color: 'var(--cor-texto-claro)', opacity: 0.9 }}>
                Este é o relatório estratégico do seu negócio. Ele mostra a "história" do seu lucro,
                separando o que é custo da operação e o que é despesa pessoal.
            </p>

            {renderPeriodSelector()}
            {renderDRE()}

        </div>
    );
}

export default DREPage;