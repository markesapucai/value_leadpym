import React from 'react';
import { Link } from 'react-router-dom';
import './landing-page.css'; // Vamos criar este arquivo de CSS
import Header from '../components/Header';

// Você pode adicionar ícones da biblioteca react-icons (npm install react-icons)
// import { FaChartLine, FaDollarSign, FaRobot } from 'react-icons/fa';

function LandingPage() {
    return (
        <div className="landing-container">
            {/* Seção 1: Hero */}
            <section className="hero-section">
                <div className="hero-content">
                    <h1 className="hero-headline">
                        Pare de adivinhar. <br />
                        Comece a <span className="highlight-text">controlar</span> sua empresa.
                    </h1>
                    <p className="hero-subheadline">
                        O LeadPym é a primeira plataforma de consultoria aumentada.
                        Faça o upload do seu extrato e receba um diagnóstico financeiro em 60 segundos.
                    </p>
                    <Link to="/register" className="cta-button">
                        Iniciar Diagnóstico Gratuito
                    </Link>
                    <small className="hero-small-text">Não precisa de cartão de crédito.</small>
                </div>
                <div className="hero-image-placeholder">
                    {/* Você pode colocar um print do seu dashboard aqui */}
                    <img src="/dashboard-mockup.png" alt="Dashboard LeadPym" /> 
                </div>
            </section>

            {/* Seção 2: O Problema */}
            <section className="problem-section">
                <h2>O caos financeiro termina aqui.</h2>
                <p>Planilhas complexas, dados perdidos, horas gastas tentando entender para onde foi o dinheiro...
                    Todo empreendedor passa por isso. Você não está sozinho.
                </p>
            </section>

            {/* Seção 3: A Solução (Features) */}
            <section className="features-section">
                <div className="feature-card">
                    {/* <FaRobot size={40} className="feature-icon" /> */}
                    <h3>Diagnóstico com IA</h3>
                    <p>Nossa IA lê seu extrato, categoriza despesas, identifica fornecedores e gera um plano de ação para cortar custos.</p>
                </div>
                <div className="feature-card">
                    {/* <FaChartLine size={40} className="feature-icon" /> */}
                    <h3>KPIs em Tempo Real</h3>
                    <p>Acompanhe Receita, Despesa e Lucro. Veja gráficos claros que mostram a saúde do seu negócio imediatamente.</p>
                </div>
                <div className="feature-card">
                    {/* <FaDollarSign size={40} className="feature-icon" /> */}
                    <h3>Margem de Contribuição</h3>
                    <p>Descubra quais produtos realmente dão lucro. Configure seus custos e saiba exatamente onde focar seus esforços de venda.</p>
                </div>
            </section>

            {/* Seção 4: Como Funciona */}
            <section className="how-it-works-section">
                <h2>Como funciona a mágica?</h2>
                <div className="steps-container">
                    <div className="step-card">
                        <span>1</span>
                        <h3>Upload</h3>
                        <p>Exporte seu extrato bancário (CSV ou Excel) e suba na plataforma.</p>
                    </div>
                    <div className="step-card">
                        <span>2</span>
                        <h3>Análise</h3>
                        <p>Em 60 segundos, nossa IA processa tudo e monta seu dashboard interativo.</p>
                    </div>
                    <div className="step-card">
                        <span>3</span>
                        <h3>Ação</h3>
                        <p>Use o "Checklist de Prontidão" e gere um relatório de consultoria para tomar decisões que salvam dinheiro.</p>
                    </div>
                </div>
            </section>

            {/* Seção 5: CTA Final */}
            <section className="final-cta-section">
                <h2>Pronto para assumir o controle?</h2>
                <p>Comece a tomar decisões baseadas em dados, não em achismos.</p>
                <Link to="/register" className="cta-button">
                    Quero meu diagnóstico agora
                </Link>
            </section>
        </div>
    );
}

export default LandingPage;