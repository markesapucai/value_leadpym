import pandas as pd
import json
import re
import numpy as np
from extensions import db 
from models import Product, CategorizationRule 

def extrair_entidade_v4(row):
    detalhes = str(row.get('detalhes', '')).strip()
    lancamento = str(row.get('lançamento', '')).lower().strip()
    if detalhes:
        if ' - ' in detalhes:
            partes = detalhes.split(' - ')
            if len(partes) > 1:
                entidade = partes[1].strip()
                if len(entidade) > 2: return entidade.capitalize()
        if len(detalhes) > 2: return detalhes.capitalize()
    PALAVRAS_IGNORADAS = {'de', 'do', 'da', 'pix', 'pagamento', 'pagto', 'compra', 'venda', 'servicos'}
    palavras = re.sub(r'[^a-zA-Z\s]', '', lancamento).split()
    for palavra in palavras:
        if palavra not in PALAVRAS_IGNORADAS and len(palavra) > 2: return palavra.capitalize()
    return "Desconhecido"

def analisar_fluxo_de_caixa(transacoes_df, saldo_inicial=0.0, user_id=None, app=None):
    regras = {}
    if user_id and app:
        with app.app_context():
            regras_do_usuario = CategorizationRule.query.filter_by(user_id=user_id).all()
            regras = {regra.entity_name: regra.category for regra in regras_do_usuario}
            print(f"--- [ANALISE] Encontradas {len(regras)} regras personalizadas para o usuário {user_id} ---")

    transacoes_df['Data'] = pd.to_datetime(transacoes_df['Data'])
    transacoes_df['Valor'] = pd.to_numeric(transacoes_df['Valor'])
    transacoes_df['Entidade'] = transacoes_df.apply(extrair_entidade_v4, axis=1)
    
    def aplicar_regra(row):
        if pd.notna(row.get('Categoria')) and row.get('Categoria') != '':
            return row['Categoria']
        if row['Entidade'] in regras:
            return regras[row['Entidade']]
        return None
    transacoes_df['Categoria'] = transacoes_df.apply(aplicar_regra, axis=1)
    
    transacoes_df = transacoes_df.sort_values(by='Data')
    
    # Cálculos principais (permanecem iguais)
    receita_total = transacoes_df[transacoes_df['Valor'] > 0]['Valor'].sum()
    despesa_total = transacoes_df[transacoes_df['Valor'] < 0]['Valor'].sum()
    lucro_liquido = receita_total + despesa_total
    
    def to_sorted_list(series):
        if isinstance(series, dict): series = pd.Series(series)
        return series.reset_index().values.tolist()

    despesas = transacoes_df[transacoes_df['Valor'] < 0].copy()
    ranking_despesas = pd.Series(dtype='float64') 
    if 'Categoria' in despesas.columns and not despesas['Categoria'].isnull().all():
        despesas['Valor'] = despesas['Valor'].abs()
        ranking_despesas = despesas.groupby('Categoria')['Valor'].sum().sort_values(ascending=False).head(5)

    # ====================================================================
    # --- CÁLCULO DA MARGEM DE CONTRIBUIÇÃO POR PRODUTO (A NOVA LÓGICA) ---
    # ====================================================================
    margem_contribuicao_por_produto = []
    if user_id and app:
        with app.app_context():
            produtos_vendidos = transacoes_df[transacoes_df['Valor'] > 0].groupby('Entidade')['Valor'].sum()
            # AGORA USAMOS AS DESPESAS POR ENTIDADE, NÃO POR CATEGORIA
            despesas_por_entidade = transacoes_df[transacoes_df['Valor'] < 0].groupby('Entidade')['Valor'].sum().abs()

            for nome_produto, receita_produto in produtos_vendidos.items():
                custo_total_produto = 0
                produto_db = Product.query.filter_by(name=nome_produto, user_id=user_id).first()

                if produto_db:
                    # Pega os NOMES DAS ENTIDADES de custo associadas a este produto
                    nomes_entidades_custo = {rule.entity_name for rule in produto_db.cost_rules}

                    # Soma as despesas APENAS das entidades associadas
                    for entidade_nome in nomes_entidades_custo:
                        if entidade_nome in despesas_por_entidade.index:
                            custo_total_produto += despesas_por_entidade[entidade_nome]

                margem = receita_produto - custo_total_produto
                margem_contribuicao_por_produto.append([nome_produto, margem])

    margem_contribuicao_por_produto.sort(key=lambda x: x[1], reverse=True)
    
    top_fornecedores = despesas.groupby('Entidade')['Valor'].sum().abs().sort_values(ascending=False).head(5)
    top_clientes = transacoes_df[transacoes_df['Valor'] > 0].groupby('Entidade')['Valor'].sum().sort_values(ascending=False).head(5)

    assinaturas_encontradas = {}
    df_despesas_assinaturas = despesas.copy()
    df_despesas_assinaturas['Mes'] = df_despesas_assinaturas['Data'].dt.month
    for entidade, group in df_despesas_assinaturas.groupby('Entidade'):
        if entidade == "Desconhecido": continue
        if group['Mes'].nunique() > 1:
            media_valor = group['Valor'].abs().mean()
            desvio_padrao = group['Valor'].abs().std()
            if pd.isna(desvio_padrao): desvio_padrao = 0
            if desvio_padrao / abs(media_valor) < 0.3: 
                assinaturas_encontradas[entidade] = media_valor
    assinaturas_ordenadas = sorted(assinaturas_encontradas.items(), key=lambda item: item[1], reverse=True)

    alertas_variacao = []
    if 'Categoria' in despesas.columns and not despesas['Categoria'].isnull().all():
        df_despesas_variacao = despesas.copy()
        df_despesas_variacao['MesAno'] = df_despesas_variacao['Data'].dt.to_period('M')
        mes_recente = df_despesas_variacao['MesAno'].max()
        num_meses_total = df_despesas_variacao['MesAno'].nunique()
        if num_meses_total > 1:
            gasto_total_por_categoria = df_despesas_variacao.groupby('Categoria')['Valor'].sum()
            media_mensal_por_categoria = gasto_total_por_categoria / num_meses_total
            gasto_mes_recente = df_despesas_variacao[df_despesas_variacao['MesAno'] == mes_recente].groupby('Categoria')['Valor'].sum()
            for categoria, gasto_recente in gasto_mes_recente.items():
                media = media_mensal_por_categoria.get(categoria, 0)
                if media > 50:
                    variacao = ((gasto_recente - media) / media) * 100
                    if variacao > 20: alertas_variacao.append(f"⚠️ Gasto com '{categoria}' aumentou {variacao:.0f}% acima da média.")
                    elif variacao < -20: alertas_variacao.append(f"✅ Gasto com '{categoria}' reduziu {abs(variacao):.0f}% abaixo da média.")
    
    fluxo_caixa_diario_data = []
    if not transacoes_df.empty:
        fluxo_diario = transacoes_df.groupby(transacoes_df['Data'].dt.date)['Valor'].sum()
        saldo_diario = fluxo_diario.cumsum() + saldo_inicial
        saldo_diario_df = saldo_diario.reset_index()
        saldo_diario_df.columns = ['data', 'saldo']
        saldo_diario_df['data'] = pd.to_datetime(saldo_diario_df['data']).dt.strftime('%d/%m')
        fluxo_caixa_diario_data = saldo_diario_df.to_dict('records')

    transacoes_nao_categorizadas = transacoes_df[transacoes_df['Categoria'].isnull()].drop_duplicates(subset=['Entidade'])

    # --- NOVO BLOCO: APRENDIZADO E PERSISTÊNCIA (COM CONTEXTO) ---
    if user_id and app:
        with app.app_context():
            # Pega as entidades únicas das receitas para serem os "Produtos"
            nomes_produtos = transacoes_df[transacoes_df['Valor'] > 0]['Entidade'].unique()
            
            # Pega produtos que JÁ existem no DB para este usuário
            produtos_existentes = {p.name for p in Product.query.filter_by(user_id=user_id).all()}

            # Adiciona apenas os produtos que ainda não foram salvos
            novos_produtos_adicionados = 0
            for nome in nomes_produtos:
                if nome not in produtos_existentes:
                    novo_produto = Product(name=nome, user_id=user_id)
                    db.session.add(novo_produto)
                    novos_produtos_adicionados += 1
            
            if novos_produtos_adicionados > 0:
                db.session.commit()
            
            print(f"--- [APRENDIZADO] Descobertos {novos_produtos_adicionados} novos produtos para o usuário {user_id} ---")
    # --- FIM DO NOVO BLOCO ---
    
    dashboard_data = {
        "kpis": { "receitaTotal": round(float(receita_total), 2), "despesaTotal": round(float(abs(despesa_total)), 2), "lucroLiquido": round(float(lucro_liquido), 2) },
        "rankingDespesas": to_sorted_list(ranking_despesas),
        "margemContribuicaoPorProduto": margem_contribuicao_por_produto,
        "topFornecedores": to_sorted_list(top_fornecedores),
        "topClientes": to_sorted_list(top_clientes),
        "assinaturas": assinaturas_ordenadas,
        "alertasVariacao": alertas_variacao,
        "fluxoCaixaDiario": fluxo_caixa_diario_data,
        "transacoesNaoCategorizadas": transacoes_nao_categorizadas.replace({np.nan: None}).to_dict('records')
    }
    return dashboard_data

if __name__ == "__main__":
    print("Este é o script de análise. Ele deve ser chamado pela API em app.py.")