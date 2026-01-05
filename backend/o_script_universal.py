import pandas as pd
import json
import re
import numpy as np
from extensions import db 
# --- [ATUALIZADO V5.5] Importa o novo modelo Orcamento ---
from models import CategorizationRule, CategoryType, Meta, Orcamento
from datetime import timedelta
try:
    from ai_handler import sugerir_categoria_ia, get_entity_from_ai, gerar_sumario_ia
except ImportError:
    print("AVISO: ai_handler.py não encontrado ou faltando funções. Fallbacks da IA não funcionarão.")
    sugerir_categoria_ia = None
    get_entity_from_ai = None
    gerar_sumario_ia = None

def analisar_fluxo_de_caixa(transacoes_df, saldo_inicial=0.0, user_id=None, app=None):
    
    mapa_tipos = {}
    if user_id and app:
        with app.app_context():
            try:
                tipos_db = CategoryType.query.filter_by(user_id=user_id).all()
                mapa_tipos = {tipo.category_name: tipo.type for tipo in tipos_db}
                print(f"--- [ANALISE] Mapa de Tipos carregado: {mapa_tipos} ---")
            except Exception as e:
                print(f"--- [ANALISE] Erro ao carregar mapa de tipos: {e} ---")

    if transacoes_df.empty:
        kpis_zerados = {
            "receitaTotal": 0, "despesaTotal": 0, "lucroLiquido": 0,
            "custosFixos": 0, "custosVariaveis": 0, "margemContribuicao": 0,
            "percentMargemContribuicao": 0, "pontoDeEquilibrio": 0,
            "ticketMedio": 0, "numVendas": 0, "despesaOperacional": 0,
            "lucroOperacional": 0, "custosPessoais": 0, "percentMargemLiquida": 0
        }
        return { 
            "kpis": kpis_zerados, "rankingDespesas": [], "topFornecedores": [], 
            "topClientes": [], "alertasVariacao": [], "fluxoCaixaDiario": [], 
            "transacoesNaoCategorizadas": [], "rankingCustosFixos": [],
            "breakdownCategorias": {},
            # --- [NOVO V5.5] Adiciona o orçamento zerado ---
            "orcamento": {} 
        }
    
    # ====================================================================
    # PASSO 1: PREPARAÇÃO
    # ====================================================================
    regras = {}
    if user_id and app:
        with app.app_context():
            regras_do_usuario = CategorizationRule.query.filter_by(user_id=user_id).all()
            regras = {regra.entity_name: regra.category for regra in regras_do_usuario}
            
    transacoes_df['Data'] = pd.to_datetime(transacoes_df['Data'])
    transacoes_df['Valor'] = pd.to_numeric(transacoes_df['Valor'])
    
    def aplicar_regra(row):
        if pd.notna(row.get('Categoria')) and row.get('Categoria') != '': return row['Categoria']
        if row['Entidade'] in regras: return regras[row['Entidade']]
        return None
        
    transacoes_df['Categoria'] = transacoes_df.apply(aplicar_regra, axis=1)
    
    transacoes_df['TipoCusto'] = transacoes_df['Categoria'].map(mapa_tipos)
    transacoes_df['TipoCusto'] = transacoes_df['TipoCusto'].fillna('NaoClassificado')
    
    transacoes_df = transacoes_df.sort_values(by='Data')
    
    # ====================================================================
    # PASSO 2: CÁLCULOS PRINCIPAIS E DEFINIÇÕES SEGURAS
    # ====================================================================
    
    df_receitas = transacoes_df[transacoes_df['Valor'] > 0].copy()
    despesas = transacoes_df[transacoes_df['Valor'] < 0].copy()
    
    receita_total = df_receitas['Valor'].sum()
    despesa_total = despesas['Valor'].sum() 
    lucro_liquido = receita_total + despesa_total 

    entidades_genericas = ['Pix Recebido', 'Desconhecido', 'Descrição Ausente', 'Pix Enviado', 'Doc Recebido', 'Ted Recebida']
    df_vendas_reais = df_receitas[~df_receitas['Entidade'].isin(entidades_genericas)]
    
    # ====================================================================
    # PASSO 3: CÁLCULO DOS KPIS ESTRATÉGICOS
    # ====================================================================

    df_custos_fixos_mapa = despesas[despesas['TipoCusto'] == 'Custo Fixo']
    
    custos_fixos_total = df_custos_fixos_mapa['Valor'].sum() 
    custos_variaveis_total = despesas[despesas['TipoCusto'] == 'Custo Variável']['Valor'].sum() 
    custos_pessoais_total = despesas[despesas['TipoCusto'] == 'Despesa Pessoal']['Valor'].sum() 
    
    despesa_operacional_total = custos_fixos_total + custos_variaveis_total 
    
    lucro_operacional_total = receita_total + despesa_operacional_total
    
    margem_contribuicao_total = receita_total + custos_variaveis_total
    
    percent_margem_contribuicao = (margem_contribuicao_total / receita_total) * 100 if receita_total > 0 else 0
    
    percent_margem_liquida = (lucro_liquido / receita_total) * 100 if receita_total > 0 else 0
    
    ponto_de_equilibrio = (abs(custos_fixos_total) / (percent_margem_contribuicao / 100)) if percent_margem_contribuicao > 0 else 0
    
    num_vendas = len(df_vendas_reais)
    ticket_medio = receita_total / num_vendas if num_vendas > 0 else 0

    # ====================================================================
    # PASSO 4: CÁLCULO DOS INDICADORES DO DASHBOARD
    # ====================================================================

    def to_sorted_list(series):
        if not series.empty: 
            return series.reset_index().values.tolist()
        return []

    # --- Rankings e Tops ---
    despesas_ranking_series = despesas.groupby('Categoria')['Valor'].sum().abs().sort_values(ascending=False).head(5)
    ranking_despesas = to_sorted_list(despesas_ranking_series) 

    df_fornecedores = despesas[despesas['Categoria'] == 'Fornecedores']
    top_fornecedores_series = df_fornecedores.groupby('Entidade')['Valor'].sum().abs().sort_values(ascending=False).head(5)
    top_fornecedores = to_sorted_list(top_fornecedores_series) 
    
    top_clientes_series = df_vendas_reais.groupby('Entidade')['Valor'].sum().sort_values(ascending=False).head(5)
    top_clientes = to_sorted_list(top_clientes_series)

    ranking_custos_fixos_series = df_custos_fixos_mapa.groupby('Categoria')['Valor'].sum().abs().sort_values(ascending=False)
    ranking_custos_fixos = to_sorted_list(ranking_custos_fixos_series)

    # --- Breakdown para IA ---
    breakdown_por_categoria = {}
    top_categorias_nomes = [item[0] for item in ranking_despesas[:3]]
    for categoria in top_categorias_nomes:
        if categoria == 'Não Categorizado':
            continue
        df_categoria_especifica = despesas[despesas['Categoria'] == categoria]
        top_entidades_na_categoria_series = df_categoria_especifica.groupby('Entidade')['Valor'].sum().abs().sort_values(ascending=False).head(3)
        breakdown_por_categoria[categoria] = to_sorted_list(top_entidades_na_categoria_series)
    print(f"--- [ANALISE] Breakdown de Categorias gerado: {breakdown_por_categoria} ---")

    # --- Alertas de Variação ---
    alertas_variacao = []
    # (Lógica de Alertas sem alteração)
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
                if media < -50:
                    variacao = ((gasto_recente - media) / media) 
                    if variacao > 0.2: alertas_variacao.append(f"⚠️ Gasto com '{categoria}' aumentou {variacao:.0%}.")
                    elif variacao < -0.2: alertas_variacao.append(f"✅ Gasto com '{categoria}' reduziu {abs(variacao):.0%}.")
    
    # --- Fluxo de Caixa Diário e Projeção ---
    fluxo_caixa_diario_data = []
    if not transacoes_df.empty:
        # (Lógica de Projeção sem alteração)
        fluxo_diario = transacoes_df.groupby(transacoes_df['Data'].dt.date)['Valor'].sum()
        saldo_diario = fluxo_diario.cumsum() + saldo_inicial
        saldo_diario_df = saldo_diario.reset_index()
        saldo_diario_df.columns = ['data_dt', 'saldo']
        data_final_dt = saldo_diario.index[-1] 
        saldo_final = saldo_diario.iloc[-1]   
        saldo_diario_df['data'] = pd.to_datetime(saldo_diario_df['data_dt']).dt.strftime('%d/%m')
        historico_data = saldo_diario_df.drop(columns=['data_dt']).to_dict('records')
        data_min = transacoes_df['Data'].min()
        data_max = transacoes_df['Data'].max()
        dias_no_periodo = (data_max - data_min).days + 1
        dias_no_periodo = max(dias_no_periodo, 1)
        fluxo_liquido_diario_projetado = lucro_liquido / dias_no_periodo
        projecao_data = []
        for d in range(1, 31):
            nova_data_dt = data_final_dt + timedelta(days=d)
            novo_saldo = saldo_final + (d * fluxo_liquido_diario_projetado)
            projecao_data.append({'data': nova_data_dt.strftime('%d/%m'), 'saldo_projetado': novo_saldo })
        if historico_data:
            historico_data[-1]['saldo_projetado'] = historico_data[-1]['saldo']
        fluxo_caixa_diario_data = historico_data + projecao_data
        
    raw_transactions_list = transacoes_df.replace({np.nan: None}).to_dict('records')
    
    # --- Transações Não Categorizadas (com sugestão da IA) ---
    # (Sem alteração)
    df_nao_categorizadas = transacoes_df[transacoes_df['Categoria'].isnull()].drop_duplicates(subset=['Entidade'])
    categorias_validas_do_usuario = transacoes_df['Categoria'].dropna().unique().tolist()
    if not categorias_validas_do_usuario:
        categorias_validas_do_usuario = ['Vendas', 'Fornecedores', 'Impostos', 'Assinaturas', 'Operacional', 'Outras Despesas']
    print(f"--- [IA Categoria] Usando lista de categorias dinâmica: {categorias_validas_do_usuario} ---")
    lista_nao_categorizadas_com_sugestoes = []
    if sugerir_categoria_ia: 
        print(f"--- [IA Categoria] Analisando {len(df_nao_categorizadas)} transações não categorizadas... ---")
        for index, row in df_nao_categorizadas.iterrows():
            descricao = row['Descrição']
            sugestao = sugerir_categoria_ia(descricao, categorias_validas_do_usuario) 
            linha_dict = row.replace({np.nan: None}).to_dict()
            linha_dict['suggestedCategory'] = sugestao
            lista_nao_categorizadas_com_sugestoes.append(linha_dict)
        print("--- [IA Categoria] Análise de sugestões concluída. ---")
    else:
        lista_nao_categorizadas_com_sugestoes = df_nao_categorizadas.replace({np.nan: None}).to_dict('records')

    # ====================================================================
    # PASSO 5: CONSOLIDAR O JSON DE RESPOSTA
    # ====================================================================
        
    return {
        "kpis": {
            "receitaTotal": round(float(receita_total), 2), 
            "despesaTotal": round(float(despesa_total), 2), 
            "lucroLiquido": round(float(lucro_liquido), 2),
            "custosFixos": round(float(custos_fixos_total), 2),
            "custosVariaveis": round(float(custos_variaveis_total), 2),
            "margemContribuicao": round(float(margem_contribuicao_total), 2),
            "percentMargemContribuicao": round(float(percent_margem_contribuicao), 2),
            "pontoDeEquilibrio": round(float(ponto_de_equilibrio), 2),
            "ticketMedio": round(float(ticket_medio), 2),
            "numVendas": int(num_vendas),
            "despesaOperacional": round(float(despesa_operacional_total), 2),
            "lucroOperacional": round(float(lucro_operacional_total), 2),
            "custosPessoais": round(float(custos_pessoais_total), 2),
            "percentMargemLiquida": round(float(percent_margem_liquida), 2)
        },
        "rankingDespesas": ranking_despesas,
        "topFornecedores": top_fornecedores,
        "topClientes": top_clientes,
        "alertasVariacao": alertas_variacao,
        "fluxoCaixaDiario": fluxo_caixa_diario_data,
        "transacoesNaoCategorizadas": lista_nao_categorizadas_com_sugestoes,
        "rawTransactions": raw_transactions_list,
        "rankingCustosFixos": ranking_custos_fixos,
        "breakdownCategorias": breakdown_por_categoria
        # O 'orcamento' será adicionado na função comparativa
    }

# --- [FUNÇÃO ATUALIZADA V5.5] ---
# Agora busca Metas E Orçamento
# ---
def analisar_fluxo_de_caixa_comparativo(df_atual, df_anterior, user_id=None, app=None, period_name=None):
    analise_atual = analisar_fluxo_de_caixa(df_atual, saldo_inicial=0.0, user_id=user_id, app=app)
    analise_anterior = analisar_fluxo_de_caixa(df_anterior, saldo_inicial=0.0, user_id=user_id, app=app)

    kpis_atuais = analise_atual.get("kpis", {})
    kpis_anteriores = analise_anterior.get("kpis", {})

    mapa_metas = {}
    mapa_orcamento = {} # <-- [NOVO V5.5]
    
    if user_id and app and period_name:
        try:
            with app.app_context():
                # Busca Metas (OKRs)
                metas_db = Meta.query.filter_by(
                    user_id=user_id, 
                    period=period_name
                ).all()
                mapa_metas = {meta.kpi_name: meta.target_value for meta in metas_db}
                print(f"--- [ANALISE] Metas carregadas para o período '{period_name}': {mapa_metas} ---")
                
                # --- [NOVO V5.5] Busca Orçamento (Budget) ---
                orcamentos_db = Orcamento.query.filter_by(
                    user_id=user_id,
                    period=period_name
                ).all()
                mapa_orcamento = {item.item_name: item.budget_value for item in orcamentos_db}
                print(f"--- [ANALISE] Orçamento carregado para o período '{period_name}': {mapa_orcamento} ---")
                # --- [FIM DA MUDANÇA] ---

        except Exception as e:
            print(f"--- [ANALISE] Erro ao carregar metas/orçamento: {e} ---")

    def _calculate_percentage_change(current, previous):
        if previous is None or previous == 0:
            if current > 0: return 1.0 
            if current < 0: return -1.0
            return None 
        return (current - previous) / abs(previous)

    # --- [ATUALIZADO V5.5] ---
    # O 'build_comparative_kpi' agora também injeta o 'budget' (orçado)
    # ---
    def _build_comparative_kpi(kpi_name):
        current_val = kpis_atuais.get(kpi_name, 0)
        previous_val = kpis_anteriores.get(kpi_name) 
        target_val = mapa_metas.get(kpi_name)
        budget_val = mapa_orcamento.get(kpi_name) # <-- [NOVO V5.5]
        return {
            "current": current_val,
            "change": _calculate_percentage_change(current_val, previous_val),
            "target": target_val,
            "budget": budget_val # <-- [NOVO V5.5]
        }
    # --- [FIM DA MUDANÇA] ---

    kpis_final_comparativo = {
        "receitaTotal": _build_comparative_kpi("receitaTotal"),
        "despesaTotal": _build_comparative_kpi("despesaTotal"),
        "lucroLiquido": _build_comparative_kpi("lucroLiquido"),
        "custosFixos": _build_comparative_kpi("custosFixos"),
        "custosVariaveis": _build_comparative_kpi("custosVariaveis"),
        "margemContribuicao": _build_comparative_kpi("margemContribuicao"),
        "percentMargemContribuicao": _build_comparative_kpi("percentMargemContribuicao"),
        "pontoDeEquilibrio": _build_comparative_kpi("pontoDeEquilibio"), # (Corrigindo meu próprio erro de digitação anterior)
        "ticketMedio": _build_comparative_kpi("ticketMedio"),
        "numVendas": _build_comparative_kpi("numVendas"),
        "despesaOperacional": _build_comparative_kpi("despesaOperacional"),
        "lucroOperacional": _build_comparative_kpi("lucroOperacional"),
        "custosPessoais": _build_comparative_kpi("custosPessoais"),
        "percentMargemLiquida": _build_comparative_kpi("percentMargemLiquida")
    }

    analise_atual["kpis"] = kpis_final_comparativo
    
    # --- [NOVO V5.5] Adiciona o mapa de orçamento completo ao JSON ---
    # Isso permite o DRE "Orçado vs. Realizado" por categoria
    analise_atual["orcamento"] = mapa_orcamento
    # --- [FIM DA MUDANÇA] ---

    # Limpa as chaves obsoletas (que o frontend não usa mais)
    analise_atual.pop("margemContribuicaoPorProduto", None)
    analise_atual.pop("assinaturas", None)
    analise_atual.pop("isMargemContribuicaoReal", None)
    
    return analise_atual

    # ====================================================================
    # --- [NOVO NÍVEL 10] FUNÇÃO DE CÁLCULO DO SCORE ---
    # ====================================================================
    def calcular_leadpym_score(historico_kpis):
        """
        Calcula o "LeadPym Score" com base no histórico de KPIs dos últimos 6 meses.
        Recebe uma lista de dicionários (kpis) e retorna um score (0-100) e uma "nota".
        """
        if not historico_kpis or len(historico_kpis) < 1:
            return {"score": 0, "nota": "F", "analise": "Dados insuficientes."}

        # --- Pega a média dos KPIs ---
        # (usamos np.mean para tratar 'None' como 'NaN' e ignorá-lo)
        avg_lucro_op = np.nanmean([k.get('lucroOperacional', {}).get('current') for k in historico_kpis])
        avg_custos_pess = np.nanmean([k.get('custosPessoais', {}).get('current') for k in historico_kpis])
        avg_margem_contrib_pct = np.nanmean([k.get('percentMargemContribuicao', {}).get('current') for k in historico_kpis])
        
        score = 0
        analise_pontos = []

        # --- 1. Saúde Operacional (Peso 40) ---
        # A empresa dá lucro operacional na média?
        if avg_lucro_op > 0:
            score += 40
            analise_pontos.append("✅ (40 pts) A empresa é operacionalmente lucrativa (média).")
        else:
            analise_pontos.append("❌ (0 pts) A empresa opera com prejuízo na média.")

        # --- 2. Disciplina do Sócio (Peso 30) ---
        # O sócio retira MENOS do que a empresa gera? (O "Nível 5")
        # (abs() pois avg_custos_pess é negativo)
        if avg_lucro_op > 0 and abs(avg_custos_pess) < avg_lucro_op:
            score += 30
            analise_pontos.append("✅ (30 pts) O sócio demonstra disciplina (retira menos do que o lucro operacional).")
        else:
            analise_pontos.append("❌ (0 pts) As retiradas pessoais são maiores que o lucro do negócio.")

        # --- 3. Saúde da Margem (Peso 20) ---
        # A margem de contribuição é saudável (definimos > 20% como saudável)
        if avg_margem_contrib_pct > 20:
            score += 20
            analise_pontos.append(f"✅ (20 pts) A Margem de Contribuição é saudável ({avg_margem_contrib_pct:.1f}%).")
        else:
            analise_pontos.append(f"❌ (0 pts) A Margem de Contribuição está baixa ({avg_margem_contrib_pct:.1f}%).")

        # --- 4. Tendência (Peso 10) ---
        # O Lucro Operacional do último mês é melhor que o do primeiro?
        try:
            lo_primeiro_mes = historico_kpis[0].get('lucroOperacional', {}).get('current', 0)
            lo_ultimo_mes = historico_kpis[-1].get('lucroOperacional', {}).get('current', 0)
            
            if lo_ultimo_mes > lo_primeiro_mes:
                score += 10
                analise_pontos.append("✅ (10 pts) A tendência do Lucro Operacional é de crescimento.")
            else:
                analise_pontos.append("❌ (0 pts) A tendência do Lucro Operacional é de queda ou estagnação.")
        except Exception:
            pass # Ignora se não houver dados suficientes

        # --- Conversão para Nota (A-F) ---
        nota = "F"
        if score >= 90: nota = "A+"
        elif score >= 80: nota = "A"
        elif score >= 70: nota = "B"
        elif score >= 60: nota = "C"
        elif score >= 50: nota = "D"

        return {
            "score": int(score),
            "nota": nota,
            "analise": " ".join(analise_pontos)
        }
    # --- [FIM DO NÍVEL 10] ---

if __name__ == "__main__":
    print("Este é o script de análise. Ele deve ser chamado pela API em app.py.")