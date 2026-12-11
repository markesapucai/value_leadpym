import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

const currency = value => Number(value || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
const labels = {
  entradasOperacionais: 'Entradas operacionais', entradasNaoOperacionais: 'Entradas não operacionais',
  saidasOperacionais: 'Saídas operacionais', saidasNaoOperacionais: 'Saídas não operacionais',
  custosFixos: 'Custos fixos', custosVariaveis: 'Custos variáveis', impostos: 'Impostos',
  folhaPagamento: 'Folha de pagamento', taxasFinanceiras: 'Taxas financeiras', marketing: 'Marketing',
  softwareFerramentas: 'Software e ferramentas', infraestrutura: 'Infraestrutura',
  retiradasSocios: 'Retiradas de sócios', custosPessoais: 'Custos pessoais',
  transferenciasInternas: 'Transferências internas', emprestimos: 'Empréstimos', investimentos: 'Investimentos',
};
const tokenHeaders = () => ({ Authorization: 'Bearer ' + localStorage.getItem('authToken') });

export default function CashDashboard() {
  const [period, setPeriod] = useState('this_month');
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);
  const [choices, setChoices] = useState({});
  const [accounts, setAccounts] = useState([]);
  const [accountId, setAccountId] = useState('');
  const [balance, setBalance] = useState(null);

  useEffect(() => {
    fetch('http://127.0.0.1:5000/api/accounts', { headers: tokenHeaders() })
      .then(response => { if (!response.ok) throw new Error('Não foi possível carregar as contas.'); return response.json(); })
      .then(setAccounts).catch(err => setError(err.message));
  }, []);

  useEffect(() => {
    if (!accountId) { setBalance(null); return; }
    const controller = new AbortController();
    setBalance(null);
    fetch('http://127.0.0.1:5000/api/accounts/' + accountId + '/balance', { headers: tokenHeaders(), signal: controller.signal })
      .then(response => { if (!response.ok) throw new Error('Não foi possível carregar o saldo da conta.'); return response.json(); })
      .then(setBalance).catch(err => { if (err.name !== 'AbortError') setError(err.message); });
    return () => controller.abort();
  }, [accountId]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true); setError(''); setChoices({});
    fetch('http://127.0.0.1:5000/api/dashboard-data?period=' + period, { headers: tokenHeaders(), signal: controller.signal })
      .then(async response => {
        const body = await response.json();
        if (!response.ok) throw new Error(body.msg || 'Não foi possível carregar os dados.');
        return body;
      })
      .then(setData)
      .catch(err => { if (err.name !== 'AbortError') setError(err.message); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [period, revision]);

  const saveCategories = async () => {
    const rules = Object.entries(choices).filter(([, categoria]) => categoria).map(([entidade, categoria]) => ({ entidade, categoria }));
    if (!rules.length) { setError('Selecione pelo menos uma categoria.'); return; }
    setBusy(true); setError(''); setNotice('');
    try {
      const response = await fetch('http://127.0.0.1:5000/api/bulk-save-rules', {
        method: 'POST', headers: { ...tokenHeaders(), 'Content-Type': 'application/json' }, body: JSON.stringify({ rules }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.msg || 'Não foi possível salvar as categorias.');
      setNotice(body.msg); setRevision(value => value + 1);
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  };

  const generateReport = async () => {
    setBusy(true); setError(''); setNotice('');
    try {
      const response = await fetch('http://127.0.0.1:5000/api/generate-report', {
        method: 'POST', headers: { ...tokenHeaders(), 'Content-Type': 'application/json' }, body: JSON.stringify({ period }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.msg || 'Não foi possível gerar o relatório.');
      const url = URL.createObjectURL(new Blob([body.report_text], { type: 'text/markdown;charset=utf-8' }));
      const link = document.createElement('a');
      link.href = url; link.download = 'relatorio-leadpym-' + period + '.md';
      document.body.appendChild(link); link.click(); link.remove(); URL.revokeObjectURL(url);
      setNotice('Relatório gerado.');
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  };

  const pending = data?.transacoesNaoCategorizadas || [];
  return <div className="card" style={{ maxWidth: 1000, margin: '2rem auto', padding: '2rem' }}>
    <h1>Fluxo de caixa</h1>
    <p>Dados das transações importadas para o período selecionado.</p>
    <label>Período: <select value={period} onChange={event => { setNotice(''); setPeriod(event.target.value); }}>
      <option value="this_month">Este mês</option><option value="last_month">Mês passado</option><option value="last_90_days">Últimos 90 dias</option>
    </select></label>
    <p><Link to="/app">Importar extratos</Link> · <Link to="/app/configuracoes">Configurações e metas</Link></p>
    {error && <p role="alert">{error}</p>}{notice && <p role="status">{notice}</p>}
    <section>
      <h2>Saldo estimado por conta</h2>
      <label>Conta: <select value={accountId} onChange={event => setAccountId(event.target.value)}>
        <option value="">Selecione</option>{accounts.map(account => <option key={account.id} value={account.id}>{account.name}</option>)}
      </select></label>
      {balance && (balance.balance_available ? <div>
        <p>Saldo informado antes dos lançamentos em {balance.opening_date}: {currency(balance.opening_balance)}</p>
        <p>Movimentação importada desde essa data: {currency(balance.movement)}.</p>
        <p><strong>Saldo estimado: {currency(balance.estimated_balance)}</strong></p>
        <p>Estimativa até hoje, baseada nos {balance.transaction_count} lançamentos importados. Extratos ausentes, linhas descartadas ou duplicatas não identificadas podem alterar o resultado. Confirme com o banco.</p>
      </div> : <p>Nenhum saldo inicial informado para esta conta.</p>)}
    </section>
    <h2>Análise consolidada</h2>
    <p>Os indicadores abaixo incluem todas as contas e os lançamentos antigos sem conta identificada.</p>
    {loading ? <p>Carregando análise...</p> : !data?.rawTransactions?.length ? <p>Não há transações neste período.</p> : <>
      <p>O movimento líquido é a soma das entradas e saídas do período; ele não representa lucro contábil nem saldo bancário.</p>
      <h2>Movimento líquido: {currency(data.kpis?.lucroLiquido?.current)}</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem' }}>
        {Object.entries({ ...labels, geracaoCaixaOperacional: 'Geração de caixa operacional' }).map(([key, label]) => {
          const item = data.kpis?.[key]; if (!item) return null;
          return <div key={key} style={{ padding: '1rem', border: '1px solid #777', borderRadius: 8 }}>
            <strong>{label}</strong><p>{currency(item.current)}</p>
            {item.target != null && <p>Meta: {currency(item.target)}</p>}
            {item.budget != null && <p>Orçamento: {currency(item.budget)}</p>}
          </div>;
        })}
      </div>
      <p>{data.rawTransactions.length} transações no período. {pending.length} descrições precisam de revisão de categoria.</p>
      {pending.length > 0 && <section>
        <h2>Revisar categorias</h2>
        <p>Escolha a categoria para cada entidade. A regra será aplicada também a lançamentos futuros com a mesma entidade.</p>
        {pending.map((transaction, index) => {
          const entity = transaction.entidade;
          return <div key={transaction.id || index} style={{ marginBottom: '1rem' }}>
            <label>{transaction.descricao} ({currency(transaction.valor)}){' '}
              <select value={choices[entity] || ''} onChange={event => setChoices(old => ({ ...old, [entity]: event.target.value }))}>
                <option value="">Selecione</option>{Object.entries(labels).map(([key, label]) => <option value={key} key={key}>{label}</option>)}
              </select>
            </label>
          </div>;
        })}
        <button type="button" disabled={busy} onClick={saveCategories}>Salvar categorias</button>
      </section>}
      <section style={{ marginTop: '2rem' }}>
        <h2>Relatório de consultoria</h2>
        <p>Os indicadores agregados serão enviados ao serviço de IA para gerar recomendações. Revise o relatório antes de tomar decisões.</p>
        <button type="button" disabled={busy} onClick={generateReport}>{busy ? 'Aguarde...' : 'Gerar relatório'}</button>
      </section>
    </>}
  </div>;
}
