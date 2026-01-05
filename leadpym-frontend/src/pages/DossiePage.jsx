import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { toast } from 'react-toastify';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

// Função auxiliar (copiada do Dashboard)
const formatarMoeda = (valor) => {
    if (typeof valor !== 'number') return 'R$ 0,00';
    return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
};

// --- [NOVO N.10] Componente "ScoreCard" ---
const ScoreCard = ({ scoreData }) => {
    if (!scoreData) return null;
    const { nota, score, analise } = scoreData;

    let scoreColor = '#d9534f'; // Vermelho (F)
    if (nota === 'A+') scoreColor = '#5cb85c'; // Verde
    else if (nota === 'A') scoreColor = '#77dd77';
    else if (nota === 'B') scoreColor = '#E0D44A'; // Amarelo
    else if (nota === 'C') scoreColor = '#FFA500'; // Laranja
    else if (nota === 'D') scoreColor = '#f0ad4e';

    return (
        <div style={{
            display: 'flex',
            flexDirection: 'row',
            gap: '2rem',
            backgroundColor: 'var(--cor-card-padrao)',
            padding: '2rem',
            borderRadius: '8px',
            border: `1px solid ${scoreColor}`,
            marginBottom: '2rem'
        }}>
            {/* O "Ponteiro" */}
            <div style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                minWidth: '150px'
            }}>
                <h4 style={{ margin: 0, color: 'var(--cor-texto-claro)', opacity: 0.8 }}>LeadPym Score</h4>
                <div style={{
                    fontSize: '4.5rem',
                    fontWeight: 'bold',
                    color: scoreColor,
                    margin: '0.5rem 0'
                }}>
                    {nota}
                </div>
                <div style={{ fontSize: '1rem', color: 'var(--cor-texto-claro)' }}>
                    ({score} / 100)
                </div>
            </div>
            {/* A Análise */}
            <div style={{ borderLeft: '1px solid var(--cor-borda)', paddingLeft: '2rem' }}>
                <h4 style={{ marginTop: 0 }}>Análise do Score:</h4>
                <p style={{ color: 'var(--cor-texto-claro)', opacity: 0.9, lineHeight: 1.6 }}>
                    {analise || "Análise indisponível."}
                </p>
            </div>
        </div>
    );
};

// --- [NOVO N.10] O Componente Principal ---
function DossiePage() {
    const [dossieData, setDossieData] = useState(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);

    // Formata os dados para os gráficos
    const formatChartData = (historico) => {
        if (!historico) return [];
        return historico.map(mes => ({
            name: mes.period_name,
            "Lucro Operacional": mes.lucroOperacional?.current || 0,
            "Retiradas Pessoais": Math.abs(mes.custosPessoais?.current || 0), // Converte para positivo
            "% Margem Contrib.": mes.percentMargemContribuicao?.current || 0,
            "Receita Total": mes.receitaTotal?.current || 0
        }));
    };
    
    // Busca os dados do Dossiê na API
    useEffect(() => {
        const fetchDossieData = async () => {
            setIsLoading(true);
            setError(null);
            const token = localStorage.getItem('authToken');
            
            try {
                toast.info("Gerando Dossiê... Isso pode levar alguns segundos.");
                const response = await fetch('http://127.0.0.1:5000/api/dossie-data', {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                const data = await response.json();
                if (!response.ok) throw new Error(data.erro || 'Falha ao buscar dados do Dossiê.');
                
                setDossieData(data);
                toast.dismiss(); // Remove o toast de "carregando"
            } catch (err) {
                setError(err.message);
                toast.error(err.message);
            } finally {
                setIsLoading(false);
            }
        };
        fetchDossieData();
    }, []);

    // --- Renderização ---
    const renderContent = () => {
        if (isLoading) {
            return <div className="card"><h2 style={{textAlign: 'center'}}>Gerando Dossiê...</h2><p style={{textAlign: 'center'}}>Analisando os últimos 6 meses. Isso pode levar até 30 segundos.</p></div>;
        }
        if (error) {
            return <div className="card error-message"><h2>Erro ao gerar Dossiê</h2><p>{error}</p></div>;
        }
        if (!dossieData || !dossieData.historico || !dossieData.score) {
            return <div className="card"><h2 style={{textAlign: 'center'}}>Dados Insuficientes</h2><p style={{textAlign: 'center'}}>Não encontramos dados históricos suficientes para gerar o dossiê.</p></div>;
        }

        const chartData = formatChartData(dossieData.historico);

        return (
            <>
                {/* 1. O Score */}
                <ScoreCard scoreData={dossieData.score} />

                {/* 2. Gráfico de Evolução do Lucro */}
                <div className="card" style={{ width: '100%', marginBottom: '2rem' }}>
                    <h3 style={{marginTop: 0}}>Evolução do Lucro Operacional (6 Meses)</h3>
                    <ResponsiveContainer width="100%" height={300}>
                        <LineChart data={chartData}>
                            <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                            <XAxis dataKey="name" stroke="#EFEFEF" />
                            <YAxis stroke="#EFEFEF" tickFormatter={(val) => `R$ ${val/1000}k`} />
                            <Tooltip 
                                formatter={(value) => formatarMoeda(value)}
                                contentStyle={{ backgroundColor: '#222', border: '1px solid #444' }}
                            />
                            <Legend />
                            <Line type="monotone" dataKey="Lucro Operacional" stroke="var(--cor-sucesso-verde)" strokeWidth={2} activeDot={{ r: 8 }} />
                            <Line type="monotone" dataKey="Receita Total" stroke="var(--cor-primaria-azul)" strokeWidth={2} />
                        </LineChart>
                    </ResponsiveContainer>
                </div>

                {/* 3. Gráfico de Disciplina (LO vs CP) */}
                <div className="card" style={{ width: '100%' }}>
                    <h3 style={{marginTop: 0}}>Disciplina do Sócio (Lucro vs. Retirada)</h3>
                    <p style={{color: 'var(--cor-texto-claro)', opacity: 0.8, marginTop: '-1rem', marginBottom: '1.5rem'}}>
                        O Dossiê é positivo quando a linha Verde (Lucro) está acima da Vermelha (Retirada).
                    </p>
                    <ResponsiveContainer width="100%" height={300}>
                        <LineChart data={chartData}>
                            <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                            <XAxis dataKey="name" stroke="#EFEFEF" />
                            <YAxis stroke="#EFEFEF" tickFormatter={(val) => `R$ ${val/1000}k`} />
                            <Tooltip 
                                formatter={(value) => formatarMoeda(value)}
                                contentStyle={{ backgroundColor: '#222', border: '1px solid #444' }}
                            />
                            <Legend />
                            <Line type="monotone" dataKey="Lucro Operacional" stroke="var(--cor-sucesso-verde)" strokeWidth={2} />
                            <Line type="monotone" dataKey="Retiradas Pessoais" stroke="var(--cor-erro-vermelho)" strokeWidth={2} />
                        </LineChart>
                    </ResponsiveContainer>
                </div>
            </>
        );
    };

    return (
        <div style={{ width: '80%', maxWidth: '900px' }}>
            <Link 
                to="/app" 
                style={{ 
                    display: 'inline-block',
                    marginBottom: '1rem', 
                    textDecoration: 'none', 
                    color: 'var(--cor-primaria-verde)',
                    fontWeight: '500' 
                }}>
                ← Voltar para o Dashboard
            </Link>
            
            <h2 style={{marginTop: 0}}>Dossiê de Crédito (Nível 10)</h2>
            <p style={{color: 'var(--cor-texto-claro)', opacity: 0.9, marginTop: '-1rem', marginBottom: '2rem'}}>
                Este é o relatório consolidado dos últimos 6 meses de gestão. Use-o para provar a saúde operacional e a disciplina financeira da empresa ao solicitar crédito.
            </p>
            
            {renderContent()}
        </div>
    );
}

export default DossiePage;