import pandas as pd
import json
import re
import numpy as np
from extensions import db 
from models import Product, CategorizationRule 
try:
    from ai_handler import sugerir_categoria_ia, get_entity_from_ai, gerar_sumario_ia # Adicione a nova função
except ImportError:
    print("AVISO: ai_handler.py não encontrado ou faltando funções. Fallbacks da IA não funcionarão.")
    sugerir_categoria_ia = None
    get_entity_from_ai = None
    gerar_sumario_ia = None

def analisar_fluxo_de_caixa(transacoes_df, saldo_inicial=0.0, user_id=None, app=None):
    if transacoes_df.empty:
        return { "kpis": {"receitaTotal": 0, "despesaTotal": 0, "lucroLiquido": 0}, "rankingDespesas": [], "margemContribuicaoPorProduto": [], "topFornecedores": [], "topClientes": [], "assinaturas": [], "alertasVariacao": [], "fluxoCaixaDiario": [], "transacoesNaoCategorizadas": [] }
    
    is_margem_contribuicao_real = False
    # ====================================================================
    # PASSO 1: PREPARAÇÃO (Sua lógica, intocada)
    # ====================================================================
    regras = {}
    if user_id and app:
        with app.app_context():
            regras_do_usuario = CategorizationRule.query.filter_by(user_id=user_id).all()
            regras = {regra.entity_name: regra.category for regra in regras_do_usuario}
    transacoes_df['Data'] = pd.to_datetime(transacoes_df['Data'])
    transacoes_df['Valor'] = pd.to_numeric(transacoes_df['Valor'])
    #transacoes_df['Entidade'] = transacoes_df.apply(extrair_entidade_v4, axis=1)
    def aplicar_regra(row):
        if pd.notna(row.get('Categoria')) and row.get('Categoria') != '': return row['Categoria']
        if row['Entidade'] in regras: return regras[row['Entidade']]
        return None
    transacoes_df['Categoria'] = transacoes_df.apply(aplicar_regra, axis=1)
    transacoes_df = transacoes_df.sort_values(by='Data')
    
    # ====================================================================
    # PASSO 2: CÁLCULOS PRINCIPAIS E DEFINIÇÕES SEGURAS
    # ====================================================================
    receita_total = transacoes_df[transacoes_df['Valor'] > 0]['Valor'].sum()
    despesa_total = transacoes_df[transacoes_df['Valor'] < 0]['Valor'].sum()
    lucro_liquido = receita_total + despesa_total
    
    def to_sorted_list(series):
        if not series.empty: return series.reset_index().values.tolist()
        return []

    despesas = transacoes_df[transacoes_df['Valor'] < 0].copy()
    df_receitas = transacoes_df[transacoes_df['Valor'] > 0].copy()
    
    # Filtramos entidades genéricas UMA VEZ para obter apenas vendas/clientes reais
    entidades_genericas = ['Pix Recebido', 'Desconhecido', 'Descrição Ausente', 'Pix Enviado', 'Doc Recebido', 'Ted Recebida']
    df_vendas_reais = df_receitas[~df_receitas['Entidade'].isin(entidades_genericas)]
    
    # ====================================================================
    # PASSO 3: CÁLCULO CORRETO DOS INDICADORES
    # ====================================================================

    # --- Ranking de Despesas à Prova de "NaN" (Lógica unificada) ---
    despesas_ranking = despesas.copy()
    despesas_ranking['Categoria'] = despesas_ranking['Categoria'].fillna('Não Categorizado')
    ranking_despesas = despesas_ranking.groupby('Categoria')['Valor'].sum().abs().sort_values(ascending=False).head(5)

    # --- Top Fornecedores (Lógica correta) ---
    df_fornecedores = despesas[despesas['Categoria'] == 'Fornecedores']
    top_fornecedores = df_fornecedores.groupby('Entidade')['Valor'].sum().abs().sort_values(ascending=False).head(5)
    
    # --- Top Clientes (Usando o DF filtrado) ---
    top_clientes = df_vendas_reais.groupby('Entidade')['Valor'].sum().sort_values(ascending=False).head(5)

    # --- Margem de Contribuição (Usando o DF filtrado) ---
    margem_contribuicao_por_produto = []
    if user_id and app:
        with app.app_context():
            # AQUI USAMOS O DF FILTRADO 'df_vendas_reais'
            produtos_vendidos = df_vendas_reais.groupby('Entidade')['Valor'].sum()
            despesas_por_entidade = despesas.groupby('Entidade')['Valor'].sum().abs()
            for nome_produto, receita_produto in produtos_vendidos.items():
                custo_total_produto = 0
                produto_db = Product.query.filter_by(name=nome_produto, user_id=user_id).first()
                if produto_db:
                    nomes_entidades_custo = {rule.entity_name for rule in produto_db.cost_rules}
                    for entidade_nome in nomes_entidades_custo:
                        if entidade_nome in despesas_por_entidade.index:
                            custo_total_produto += despesas_por_entidade[entidade_nome]
                margem = receita_produto - custo_total_produto
                margem_contribuicao_por_produto.append([nome_produto, margem])
                is_margem_contribuicao_real = True
    margem_contribuicao_por_produto.sort(key=lambda x: x[1], reverse=True)

    assinaturas_encontradas = {}
    assinaturas_ordenadas = []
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


    raw_transactions_list = transacoes_df.replace({np.nan: None}).to_dict('records')
    # --- NOVO BLOCO: APRENDIZADO E PERSISTÊNCIA (COM CONTEXTO) ---
    if user_id and app:
        with app.app_context():
            # Pega as entidades únicas das receitas para serem os "Produtos"
            nomes_produtos = transacoes_df[transacoes_df['Valor'] > 0]['Entidade'].unique()
            produtos_existentes = {p.name for p in Product.query.filter_by(user_id=user_id).all()}
            novos_produtos_adicionados = 0
            for nome in nomes_produtos:
                if nome not in produtos_existentes:
                    novo_produto = Product(name=nome, user_id=user_id)
                    db.session.add(novo_produto)
                    novos_produtos_adicionados += 1
            
            if novos_produtos_adicionados > 0:
                db.session.commit()
    
    df_nao_categorizadas = transacoes_df[transacoes_df['Categoria'].isnull()].drop_duplicates(subset=['Entidade'])
    
    # --- A MUDANÇA CRUCIAL ---
    # 1. Criamos a lista de categorias válidas dinamicamente,
    #    baseado no que o próprio usuário já categorizou na planilha.
    categorias_validas_do_usuario = transacoes_df['Categoria'].dropna().unique().tolist()
    
    # 2. Se a lista estiver vazia (ex: 1º upload, planilha sem categorias),
    #    usamos um fallback genérico para a IA ter por onde começar.
    if not categorias_validas_do_usuario:
        categorias_validas_do_usuario = ['Vendas', 'Fornecedores', 'Impostos', 'Assinaturas', 'Operacional', 'Outras Despesas']

    print(f"--- [IA Categoria] Usando lista de categorias dinâmica: {categorias_validas_do_usuario} ---")

    lista_nao_categorizadas_com_sugestoes = []
    
    if sugerir_categoria_ia: # Só tenta se a função de IA foi importada
        print(f"--- [IA Categoria] Analisando {len(df_nao_categorizadas)} transações não categorizadas... ---")
        for index, row in df_nao_categorizadas.iterrows():
            descricao = row['Descrição']
            # 3. Passamos a lista DINÂMICA para a IA
            sugestao = sugerir_categoria_ia(descricao, categorias_validas_do_usuario) 
            
            linha_dict = row.replace({np.nan: None}).to_dict()
            linha_dict['suggestedCategory'] = sugestao
            
            lista_nao_categorizadas_com_sugestoes.append(linha_dict)
        print("--- [IA Categoria] Análise de sugestões concluída. ---")
    else:
        # Se a IA falhar, retorna a lista sem sugestões
        lista_nao_categorizadas_com_sugestoes = df_nao_categorizadas.replace({np.nan: None}).to_dict('records')

        
    return {
        "kpis": { "receitaTotal": round(float(receita_total), 2), "despesaTotal": round(float(despesa_total), 2), "lucroLiquido": round(float(lucro_liquido), 2) },
        "rankingDespesas": to_sorted_list(ranking_despesas),
        "margemContribuicaoPorProduto": margem_contribuicao_por_produto,
        "topFornecedores": to_sorted_list(top_fornecedores),
        "topClientes": to_sorted_list(top_clientes),
        "assinaturas": assinaturas_ordenadas,
        "alertasVariacao": alertas_variacao,
        "fluxoCaixaDiario": fluxo_caixa_diario_data,
        "transacoesNaoCategorizadas": lista_nao_categorizadas_com_sugestoes,
        "rawTransactions": raw_transactions_list,
        "isMargemContribuicaoReal": is_margem_contribuicao_real
    }

def analisar_fluxo_de_caixa_comparativo(df_atual, df_anterior, user_id=None, app=None):
    # Primeiro, rodamos a análise completa no período ATUAL
    analise_atual = analisar_fluxo_de_caixa(df_atual, saldo_inicial=0.0, user_id=user_id, app=app)
    
    # Depois, rodamos a mesma análise, mas apenas para os KPIs, no período ANTERIOR
    analise_anterior = analisar_fluxo_de_caixa(df_anterior, saldo_inicial=0.0, user_id=user_id, app=app)

    kpis_atuais = analise_atual.get("kpis", {})
    kpis_anteriores = analise_anterior.get("kpis", {})

    def _calculate_percentage_change(current, previous):
        if previous is None or previous == 0:
            return None # Evita divisão por zero e comparações com zero
        return (current - previous) / abs(previous)

    # Monta o novo objeto de KPIs comparativos
    kpis_final_comparativo = {
        "receitaTotal": {
            "current": kpis_atuais.get("receitaTotal", 0),
            "change": _calculate_percentage_change(kpis_atuais.get("receitaTotal", 0), kpis_anteriores.get("receitaTotal"))
        },
        "despesaTotal": {
            "current": kpis_atuais.get("despesaTotal", 0),
            "change": _calculate_percentage_change(kpis_atuais.get("despesaTotal", 0), kpis_anteriores.get("despesaTotal"))
        },
        "lucroLiquido": {
            "current": kpis_atuais.get("lucroLiquido", 0),
            "change": _calculate_percentage_change(kpis_atuais.get("lucroLiquido", 0), kpis_anteriores.get("lucroLiquido"))
        }
    }

    # Substitui os KPIs antigos pelos novos KPIs comparativos no resultado final
    analise_atual["kpis"] = kpis_final_comparativo

    return analise_atual

if __name__ == "__main__":
    print("Este é o script de análise. Ele deve ser chamado pela API em app.py.")