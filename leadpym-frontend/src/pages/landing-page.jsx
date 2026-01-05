import React from 'react';
import { Link } from 'react-router-dom';
import './landing-page.css'; // Vamos criar este arquivo de CSS
import Header from '../components/Header';

// Você pode adicionar ícones da biblioteca react-icons (npm install react-icons)
// import { FaShieldAlt, FaPiggyBank, FaRocket } from 'react-icons/fa';

function LandingPage() {
    return (
        <div className="landing-container">
            {/* Seção 1: Hero */}
            <section className="hero-section">
                <div className="hero-content">
                    <h1 className="hero-headline">
                        Seu banco não entende seus números? <br />
                        Nós <span className="highlight-text">traduzimos</span> seu extrato.
                    </h1>
                    <p className="hero-subheadline">
                        O LeadPym é a primeira plataforma de **Auditoria para Crédito**.
                        Nós pegamos seu extrato caótico e o transformamos no "Dossiê de Crédito" que bancos e investidores precisam para aprovar seu capital.
                    </p>
                    <Link to="/register" className="cta-button">
                        {/* [MUDANÇA DE TEXTO] */}
                        Gerar meu Diagnóstico de Prontidão
                    </Link>
                    <small className="hero-small-text">Comece agora. Descubra o "Score" da sua empresa.</small>
                </div>
                <div className="hero-image-placeholder">
                    {/* (Manteve) Sugestão: Use um print do DossiêPage ou do DREPage aqui */}
                    <img src="/dashboard-mockup.png" alt="Dashboard LeadPym" /> 
                </div>
            </section>

            {/* Seção 2: O Problema */}
            <section className="problem-section">
                {/* [MUDANÇA DE TEXTO] Focado na dor do crédito e da mistura Pessoal/Empresa */}
                <h2>Seu Lucro real está escondido (e o banco não vê).</h2>
                <p>
                    Você mistura contas pessoais e da empresa? Seu extrato é uma bagunça que o gerente do banco não entende?
                    Você sabe que sua empresa dá lucro, mas não consegue *provar*? Você não está sozinho.
                </p>
            </section>

            {/* Seção 3: A Solução (Features - O "Ouro" traduzido) */}
            <section className="features-section">
                {/* [MUDANÇA DE TEXTO] Focado no Nível 5 */}
                <div className="feature-card">
                    {/* <FaShieldAlt size={40} className="feature-icon" /> */}
                    <h3>Auditoria Empresa vs. Pessoal</h3>
                    <p>Nosso "Bisturi" (Nível 9.1) separa o que é gasto do *negócio* (Custo Operacional) do que é *seu* (Retirada Pessoal). Descubra o `Lucro Operacional` real pela primeira vez.</p>
                </div>
                {/* [MUDANÇA DE TEXTO] Focado no Nível 3 */}
                <div className="feature-card">
                    {/* <FaPiggyBank size={40} className="feature-icon" /> */}
                    <h3>Projeção de Caixa Real</h3>
                    <p>Nossa "Bola de Cristal" usa seus dados reais para prever (com precisão) se você terá caixa para pagar as contas em 30 dias [cite: image_a3b737.png]. Chega de surpresas.</p>
                </div>
                {/* [MUDANÇA DE TEXTO] Focado no Nível 10 */}
                <div className="feature-card">
                    {/* <FaRocket size={40} className="feature-icon" /> */}
                    <h3>Dossiê de Prontidão para Crédito</h3>
                    <p>Prove seu valor. Geramos um `DRE Gerencial` e um `LeadPym Score` que mostram a bancos e investidores que sua empresa é saudável, disciplinada e pronta para receber capital.</p>
                </div>
            </section>

            {/* Seção 4: Como Funciona */}
            <section className="how-it-works-section">
                <h2>A jornada para o seu "Score A+"</h2>
                <div className="steps-container">
                    <div className="step-card">
                        <span>1</span>
                        <h3>Upload (O Caos)</h3>
                        <p>Exporte seu extrato bancário (CSV ou Excel) e suba na plataforma.</p>
                    </div>
                    <div className="step-card">
                        <span>2</span>
                        <h3>Análise (O Diagnóstico)</h3>
                        <p>Em 60 segundos, nossa IA processa tudo e monta seu diagnóstico (Lucro Operacional, Margens, Projeção).</p>
                    </div>
                    <div className="step-card">
                        <span>3</span>
                        <h3>Ação (O Dossiê)</h3>
                        {/* [MUDANÇA DE TEXTO] */}
                        <p>Gere seu "Dossiê de Crédito" (Nível 10) e o Plano de Ação 10/10 da IA, mostrando *exatamente* o que fazer para melhorar seu 'Score'.</p>
                    </div>
                </div>
            </section>

            {/* Seção 5: CTA Final */}
            <section className="final-cta-section">
                {/* [MUDANÇA DE TEXTO] */}
                <h2>Pronto para destravar seu crescimento?</h2>
                <p>Pare de brigar com o gerente. Comece a falar a língua dos investidores.</p>
                <Link to="/register" className="cta-button">
                    Quero meu Diagnóstico de Prontidão
                </Link>
            </section>
        </div>
    );
}

export default LandingPage;