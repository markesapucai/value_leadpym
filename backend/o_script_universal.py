# o_script_universal.py - VERSÃO 100% COMPLETA COM ANÁLISE DE VARIAÇÃO
import pandas as pd
import json
import re

def extrair_entidade_v4(row):
    detalhes = str(row.get('detalhes', '')).strip()
    lancamento = str(row.get('lançamento', '')).lower().strip()
    if detalhes:
        if ' - ' in detalhes:
            partes = detalhes.split(' - ')
            if len(partes) > 1:
                entidade = partes[1].strip()
                if len(entidade) > 2:
                    return entidade.capitalize()
        if len(detalhes) > 2:
            return detalhes.capitalize()
    PALAVRAS_IGNORADAS = {'de', 'do', 'da', 'pix', 'pagamento', 'pagto', 'compra', 'venda', 'servicos'}
    palavras = re.sub(r'[^a-zA-Z\s]', '', lancamento).split()
    for palavra in palavras:
        if palavra not in PALAVRAS_IGNORADAS and len(palavra) > 2:
            return palavra.capitalize()
    return "Desconhecido"


def analisar_fluxo_de_caixa(transacoes_df):
    regras = {}
    try:
        with open('regras_de_categorizacao.json', 'r', encoding='utf-8') as f:
            regras = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        pass # Se não houver regras, continuamos

    # --- CORREÇÃO DE ORDEM ---
    # Passo 1: Padroniza colunas básicas
    transacoes_df['Data'] = pd.to_datetime(transacoes_df['Data'])
    transacoes_df['Valor'] = pd.to_numeric(transacoes_df['Valor'])

    # Passo 2: CRIA a coluna 'Entidade'. Essencial que seja feito agora.
    transacoes_df['Entidade'] = transacoes_df.apply(extrair_entidade_v4, axis=1)

    # Passo 3: Define a função que USA a 'Entidade'
    def aplicar_regra(row):
        if pd.notna(row.get('Categoria')):
            return row['Categoria']
        if row['Entidade'] in regras:
            return regras[row['Entidade']]
        return None

    # Passo 4: Agora sim, APLICA as regras para criar a 'Categoria'
    transacoes_df['Categoria'] = transacoes_df.apply(aplicar_regra, axis=1)
    
    transacoes_df = transacoes_df.sort_values(by='Data')

    receita_total = transacoes_df[transacoes_df['Valor'] > 0]['Valor'].sum()
    despesa_total = transacoes_df[transacoes_df['Valor'] < 0]['Valor'].sum()
    
    lucro_liquido = receita_total + despesa_total
    
    despesas = transacoes_df[transacoes_df['Valor'] < 0].copy()
    ranking_despesas = pd.Series(dtype='float64') 
    
    if 'Categoria' in despesas.columns and not despesas['Categoria'].isnull().all():
        despesas['Valor'] = despesas['Valor'].abs()
        ranking_despesas = despesas.groupby('Categoria')['Valor'].sum().sort_values(ascending=False).head(5)
        
    lucratividade_produto = {}
    
    if 'Produto/Serviço Associado' in transacoes_df.columns and not transacoes_df['Produto/Serviço Associado'].isnull().all():
        transacoes_produto = transacoes_df.dropna(subset=['Produto/Serviço Associado'])
        if not transacoes_produto.empty:
            resultado_produto = transacoes_produto.groupby('Produto/Serviço Associado')['Valor'].sum()
            lucratividade_produto = resultado_produto.to_dict()
            
    df_despesas_ranking = transacoes_df[transacoes_df['Valor'] < 0]
    top_fornecedores = df_despesas_ranking.groupby('Entidade')['Valor'].sum().abs().sort_values(ascending=False).head(5)
    
    df_receitas = transacoes_df[transacoes_df['Valor'] > 0]
    top_clientes = df_receitas.groupby('Entidade')['Valor'].sum().sort_values(ascending=False).head(5)
    
    assinaturas_encontradas = {}
    
    df_despesas_assinaturas = transacoes_df[transacoes_df['Valor'] < 0].copy()
    df_despesas_assinaturas['Mes'] = df_despesas_assinaturas['Data'].dt.month
    
    for entidade, group in df_despesas_assinaturas.groupby('Entidade'):
        if entidade == "Desconhecido": continue
        if group['Mes'].nunique() > 1:
            media_valor = group['Valor'].mean()
            desvio_padrao = group['Valor'].std()
            if pd.isna(desvio_padrao): desvio_padrao = 0
            if desvio_padrao / abs(media_valor) < 0.3: 
                assinaturas_encontradas[entidade] = abs(media_valor)
                
    assinaturas_ordenadas = sorted(assinaturas_encontradas.items(), key=lambda item: item[1], reverse=True)
    alertas_variacao = []
    
    df_despesas_variacao = transacoes_df[transacoes_df['Valor'] < 0].copy()
    if 'Categoria' in df_despesas_variacao.columns and not df_despesas_variacao['Categoria'].isnull().all():
        df_despesas_variacao['MesAno'] = df_despesas_variacao['Data'].dt.to_period('M')
        mes_recente = df_despesas_variacao['MesAno'].max()
        num_meses_total = df_despesas_variacao['MesAno'].nunique()
        if num_meses_total > 1:
            gasto_total_por_categoria = df_despesas_variacao.groupby('Categoria')['Valor'].sum().abs()
            media_mensal_por_categoria = gasto_total_por_categoria / num_meses_total
            gasto_mes_recente = df_despesas_variacao[df_despesas_variacao['MesAno'] == mes_recente].groupby('Categoria')['Valor'].sum().abs()
            for categoria, gasto_recente in gasto_mes_recente.items():
                media = media_mensal_por_categoria.get(categoria, 0)
                if media > 50:
                    variacao = ((gasto_recente - media) / media) * 100
                    if variacao > 20: alertas_variacao.append(f"⚠️ Gasto com '{categoria}' aumentou {variacao:.0f}% acima da média.")
                    elif variacao < -20: alertas_variacao.append(f"✅ Gasto com '{categoria}' reduziu {abs(variacao):.0f}% abaixo da média.")
    
    fluxo_caixa_diario_data = []
    
    if not transacoes_df.empty:
        fluxo_diario = transacoes_df.groupby(transacoes_df['Data'].dt.date)['Valor'].sum()
        saldo_diario = fluxo_diario.cumsum()
        saldo_diario_df = saldo_diario.reset_index()
        saldo_diario_df.columns = ['data', 'saldo']
        saldo_diario_df['data'] = pd.to_datetime(saldo_diario_df['data']).dt.strftime('%d/%m')
        fluxo_caixa_diario_data = saldo_diario_df.to_dict('records')

    def to_sorted_list(series):
        if isinstance(series, dict): series = pd.Series(series)
        return series.reset_index().values.tolist()

    dashboard_data = {
        "kpis": { "receitaTotal": round(float(receita_total), 2), "despesaTotal": round(float(abs(despesa_total)), 2), "lucroLiquido": round(float(lucro_liquido), 2) },
        "rankingDespesas": to_sorted_list(ranking_despesas),
        "lucratividadePorProduto": to_sorted_list(pd.Series(lucratividade_produto)),
        "topFornecedores": to_sorted_list(top_fornecedores),
        "topClientes": to_sorted_list(top_clientes),
        "assinaturas": assinaturas_ordenadas,
        "alertasVariacao": alertas_variacao,
        "fluxoCaixaDiario": fluxo_caixa_diario_data
    }
    return dashboard_data

if __name__ == "__main__":
    print("Este é o script de análise. Ele deve ser chamado pela API em app.py.")