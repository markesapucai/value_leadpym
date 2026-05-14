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

def gerar_retorno_vazio():
    """Retorna a estrutura padrão zerada para evitar quebras no front"""
    kpi_template = {"current": 0, "target": None, "budget": None, "change": 0}
    return {
        "kpis": {
            "receitaTotal": kpi_template,
            "custosVariaveis": kpi_template,
            "margemContribuicao": kpi_template,
            "custosFixos": kpi_template,
            "lucroOperacional": kpi_template,
            "custosPessoais": kpi_template,
            "retiradasSocios": kpi_template,
            "lucroLiquido": kpi_template,
            "pontoEquilibrio": kpi_template,
            "ticketMedio": kpi_template
        },
        "breakdownCategorias": {},
        "fluxoCaixaDiario": [],
        "rankingDespesas": [],
        "rawTransactions": [],
        "transacoesNaoCategorizadas": []
    }

def analisar_fluxo_de_caixa(transacoes_df, saldo_inicial=0.0, user_id=None, app=None):
    if transacoes_df is None or transacoes_df.empty:
        return gerar_retorno_vazio()

    # ====================================================================
    # PASSO 0: PADRONIZAÇÃO E LIMPEZA (BLINDAGEM TOTAL)
    # ====================================================================
    mapeamento_colunas = {
        'value': 'Valor', 'valor': 'Valor',
        'description': 'Descrição', 'descrição': 'Descrição',
        'category': 'Categoria', 'categoria': 'Categoria',
        'date': 'Data', 'data': 'Data',
        'entity': 'Entidade', 'entidade': 'Entidade'
    }
    
    transacoes_df = transacoes_df.rename(columns={k: v for k, v in mapeamento_colunas.items() if k in transacoes_df.columns})
    
    # Garante que a coluna 'Valor' existe e é numérica
    if 'Valor' not in transacoes_df.columns:
        for col in transacoes_df.columns:
            if col.lower() == 'valor':
                transacoes_df = transacoes_df.rename(columns={col: 'Valor'})
                break

    # FORÇAR CONVERSÃO DE TIPOS (Aqui resolve o erro do .dt)
    transacoes_df['Valor'] = pd.to_numeric(transacoes_df['Valor'], errors='coerce').fillna(0).round(2)
    
    # O errors='coerce' transforma datas ruins em "NaT" (Not a Time), evitando o erro crítico
    transacoes_df['Data'] = pd.to_datetime(transacoes_df['Data'], errors='coerce')
    
    # Remove linhas onde a data ficou vazia (NaT) para não quebrar os cálculos
    transacoes_df = transacoes_df.dropna(subset=['Data'])

    # [NOVO] Identifica o mês de referência (Ex: Março/2026)
    meses_ptbr = {
        1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril', 5: 'Maio', 6: 'Junho',
        7: 'Julho', 8: 'Agosto', 9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
    }
    
    mes_referencia = "Período Indefinido"
    if not transacoes_df.empty:
        ultima_data = transacoes_df['Data'].iloc[-1]
        mes_referencia = f"{meses_ptbr[ultima_data.month]}/{ultima_data.year}"
    
    # ====================================================================
    # PASSO 1: MAPEAMENTO DE REGRAS E TIPOS (ORGÂNICO)
    # ====================================================================
    mapa_tipos = {}
    regras_usuario = {}

    if user_id and app:
        with app.app_context():
            # 1. Carrega como cada CATEGORIA se comporta (Fixo, Variável, etc)
            tipos_db = CategoryType.query.filter_by(user_id=user_id).all()
            mapa_tipos = {tipo.category_name: tipo.type for tipo in tipos_db}
            
            # 2. Carrega as REGRAS que o usuário criou (Entidade -> Categoria)
            regras_db = CategorizationRule.query.filter_by(user_id=user_id).all()
            regras_usuario = {regra.entity_name: regra.category for regra in regras_db}

    # [NOVO] Dicionário de palavras-chave para categorias automáticas
    DICIONARIO_REGRAS = {
        'RECEBIDO': ('Receita', 'Receita'),
        'VENDA': ('Receita', 'Receita'),
        'CASHBACK': ('Receita', 'Receita'),
        'PIX ENVIADO': ('Outras Despesas', 'Custo Variável'),
        'ALUGUEL': ('Infraestrutura', 'Custo Fixo'),
        'SALARIO': ('Equipe', 'Custo Fixo'),
        'FORNECEDOR': ('Fornecedores', 'Custo Variável'),
        'IMPOSTO': ('Impostos', 'Custo Variável'),
        'MERCADO': ('Suprimentos', 'Custo Variável'),
        'SOFTWARE': ('Ferramentas', 'Custo Fixo')
    }

    def definir_categoria_organica(row):
        # 1. Se já tem categoria vinda do banco, mantém
        cat_atual = str(row.get('Categoria', '')).strip()
        if cat_atual != '' and cat_atual != 'None' and cat_atual != 'Sem Categoria':
            return cat_atual
        
        # 2. Tenta aplicar regra baseada na Descrição
        desc = str(row.get('Descrição', '')).upper()
        for termo, (cat_sugerida, tipo_sugerido) in DICIONARIO_REGRAS.items():
            if termo in desc:
                return cat_sugerida
        
        return 'Sem Categoria'

    transacoes_df['Categoria'] = transacoes_df.apply(definir_categoria_organica, axis=1)
    
    # Atualiza o Tipo de Custo baseado na nova categoria
    def definir_tipo_custo(row):
        cat = row['Categoria']
        # Primeiro olha no mapa do banco
        if cat in mapa_tipos: return mapa_tipos[cat]
        # Se não, olha no nosso dicionário de fallback
        for termo, (cat_sug, tipo_sug) in DICIONARIO_REGRAS.items():
            if cat == cat_sug: return tipo_sug
        return 'NaoClassificado'

    transacoes_df['TipoCusto'] = transacoes_df.apply(definir_tipo_custo, axis=1)
    
    # Ordenação cronológica
    transacoes_df = transacoes_df.sort_values(by='Data')
    
    # ====================================================================
    # PASSO 2: SEPARAÇÃO ATÔMICA (RECEITAS VS DESPESAS)
    # ====================================================================
    # Usamos cópias para evitar avisos de SettingWithCopy do Pandas
    df_receitas = transacoes_df[transacoes_df['Valor'] > 0].copy()
    df_despesas = transacoes_df[transacoes_df['Valor'] < 0].copy()
    
    receita_total = df_receitas['Valor'].sum()
    despesa_total = df_despesas['Valor'].sum() # Valor negativo
    lucro_liquido = receita_total + despesa_total 

    # Entidades que não representam vendas reais (ajuste conforme seu banco)
    entidades_ignorar_vendas = ['Pix Recebido', 'Transferência entre Contas', 'Saldo Inicial']
    df_vendas_reais = df_receitas[~df_receitas['Entidade'].isin(entidades_ignorar_vendas)]
    
    # ====================================================================
    # PASSO 3: CÁLCULOS DE ENGENHARIA FINANCEIRA (KPIS)
    # ====================================================================

    # 1. Custos Fixos (O que mantém a porta aberta)
    custos_fixos_total = df_despesas[df_despesas['TipoCusto'] == 'Custo Fixo']['Valor'].sum()
    
    # 2. Custos Variáveis (O que varia com a venda/operação)
    custos_variaveis_total = df_despesas[df_despesas['TipoCusto'] == 'Custo Variável']['Valor'].sum()
    
    # 3. Despesas Pessoais (O "Pró-labore" ou retiradas do sócio - Crucial para o Score)
    custos_pessoais_total = df_despesas[df_despesas['TipoCusto'] == 'Despesa Pessoal']['Valor'].sum()
    
    # 4. Margem de Contribuição (Receita - Custos Variáveis)
    # Nota: custos_variaveis_total é negativo, por isso somamos.
    margem_contribuicao_total = receita_total + custos_variaveis_total
    percent_margem_contribuicao = (margem_contribuicao_total / receita_total * 100) if receita_total > 0 else 0
    
    # 5. Lucro Operacional (O que o negócio gera ANTES das retiradas pessoais e impostos não operacionais)
    despesa_operacional_total = custos_fixos_total + custos_variaveis_total
    lucro_operacional_total = receita_total + despesa_operacional_total
    
    # 6. Ponto de Equilíbrio (Quanto preciso faturar para não ter prejuízo)
    # PE = Custos Fixos / % Margem de Contribuição
    ponto_de_equilibrio = (abs(custos_fixos_total) / (percent_margem_contribuicao / 100)) if percent_margem_contribuicao > 0 else 0
    
    # 7. Métricas de Vendas
    num_vendas = len(df_vendas_reais)
    ticket_medio = receita_total / num_vendas if num_vendas > 0 else 0

    # ====================================================================
    # PASSO 4: RANKINGS E AGRUPAMENTOS (PARA O DASHBOARD)
    # ====================================================================

    def preparar_lista_ranking(df_origem, coluna_agrupadora, top_n=5):
        if df_origem.empty: return []
        return (df_origem.groupby(coluna_agrupadora)['Valor']
                .sum().abs()
                .sort_values(ascending=False)
                .head(top_n)
                .reset_index()
                .values.tolist())

    ranking_despesas = preparar_lista_ranking(df_despesas, 'Categoria')
    top_fornecedores = preparar_lista_ranking(df_despesas[df_despesas['Categoria'] == 'Fornecedores'], 'Entidade')
    top_clientes = preparar_lista_ranking(df_vendas_reais, 'Entidade')
    ranking_custos_fixos = preparar_lista_ranking(df_despesas[df_despesas['TipoCusto'] == 'Custo Fixo'], 'Categoria', top_n=10)

    def to_sorted_list(series):
        return (
            series.sort_values(ascending=False)
            .reset_index()
            .to_dict(orient='records')
        )

    # --- Breakdown para IA ---
    breakdown_por_categoria = {}
    top_categorias_nomes = [item[0] for item in ranking_despesas[:3]]
    for categoria in top_categorias_nomes:
        if categoria == 'Não Categorizado':
            continue
        df_categoria_especifica = df_despesas[df_despesas['Categoria'] == categoria]
        top_entidades_na_categoria_series = df_categoria_especifica.groupby('Entidade')['Valor'].sum().abs().sort_values(ascending=False).head(3)
        breakdown_por_categoria[categoria] = to_sorted_list(top_entidades_na_categoria_series)
    print(f"--- [ANALISE] Breakdown de Categorias gerado: {breakdown_por_categoria} ---")

    # --- Alertas de Variação ---
    alertas_variacao = []
    # (Lógica de Alertas sem alteração)
    if 'Categoria' in df_despesas.columns and not df_despesas['Categoria'].isnull().all():
        df_despesas_variacao = df_despesas.copy()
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
    # ====================================================================
    # PASSO 5: FLUXO DE CAIXA DIÁRIO E PROJEÇÃO (DETERMINÍSTICO)
    # ====================================================================
    fluxo_caixa_diario_data = []
    if not transacoes_df.empty:
        # Agrupa por dia e calcula saldo acumulado
        fluxo_diario = transacoes_df.groupby(transacoes_df['Data'].dt.date)['Valor'].sum()
        saldo_diario = (fluxo_diario.cumsum() + saldo_inicial).round(2)
        
        historico_data = [
            {'data': data.strftime('%d/%m'), 'saldo': float(saldo)}
            for data, saldo in saldo_diario.items()
        ]
        
        # Cálculo de Projeção Linear (Baseado na média do período atual)
        data_max = transacoes_df['Data'].max()
        data_min = transacoes_df['Data'].min()
        dias_periodo = max((data_max - data_min).days, 1)
        media_liquida_diaria = lucro_liquido / dias_periodo
        
        projecao_data = []
        ultimo_saldo = float(saldo_diario.iloc[-1])
        for i in range(1, 31):
            nova_data = data_max + timedelta(days=i)
            valor_projetado = round(float(ultimo_saldo + (i * media_liquida_diaria)), 2)
            projecao_data.append({
                'data': nova_data.strftime('%d/%m'),
                'saldo_projetado': valor_projetado
            })
        
        # Une histórico e projeção
        if historico_data:
            historico_data[-1]['saldo_projetado'] = historico_data[-1]['saldo']
        fluxo_caixa_diario_data = historico_data + projecao_data
        
    
    # ====================================================================
    # PASSO 6: SUGESTÕES DA IA (APENAS RÓTULOS, SEM AFETAR CÁLCULOS)
    # ====================================================================
    # Filtramos o que realmente não tem categoria para a IA tentar ajudar
    df_pendentes = transacoes_df[transacoes_df['Categoria'].isnull()].copy()
    # Removemos duplicatas de descrição para economizar tokens/tempo de IA
    df_pendentes_unicos = df_pendentes.drop_duplicates(subset=['Entidade'])
    
    lista_nao_categorizadas = []
    categorias_existentes = list(mapa_tipos.keys()) if mapa_tipos else ["Vendas", "Fornecedores", "Operacional"]

    for _, row in df_pendentes_unicos.iterrows():
        sugestao = None
        if sugerir_categoria_ia:
            # A IA apenas sugere com base na descrição original
            sugestao = sugerir_categoria_ia(row['Descrição'], categorias_existentes)
        
        item_dict = row.replace({np.nan: None}).to_dict()
        item_dict['suggestedCategory'] = sugestao
        lista_nao_categorizadas.append(item_dict)

    # Prepara transações brutas para o frontend (JSON serializable)
    raw_transactions_list = transacoes_df.replace({np.nan: None}).to_dict('records')
    # ====================================================================
    # PASSO 5: CONSOLIDAR O JSON DE RESPOSTA
    # ====================================================================
        
    return {
        "mesReferencia": mes_referencia, # Adicionado aqui!
        "kpis": {
            "receitaTotal": {"current": round(float(receita_total), 2)},
            "despesaTotal": {"current": round(float(despesa_total), 2)},
            "lucroLiquido": {"current": round(float(lucro_liquido), 2)},
            "custosFixos": {"current": round(float(custos_fixos_total), 2)},
            "custosVariaveis": {"current": round(float(custos_variaveis_total), 2)},
            "margemContribuicao": {"current": round(float(margem_contribuicao_total), 2)},
            "percentMargemContribuicao": {"current": round(float(percent_margem_contribuicao), 2)},
            "pontoDeEquilibrio": {"current": round(float(ponto_de_equilibrio), 2)},
            "ticketMedio": {"current": round(float(ticket_medio), 2)},
            "numVendas": {"current": int(num_vendas)},
            "despesaOperacional": {"current": round(float(despesa_operacional_total), 2)},
            "lucroOperacional": {"current": round(float(lucro_operacional_total), 2)},
            "custosPessoais": {"current": round(float(custos_pessoais_total), 2)}
        },
        "rankingDespesas": ranking_despesas,
        "topFornecedores": top_fornecedores,
        "topClientes": top_clientes,
        "fluxoCaixaDiario": fluxo_caixa_diario_data,
        "transacoesNaoCategorizadas": lista_nao_categorizadas,
        "rawTransactions": raw_transactions_list,
        "rankingCustosFixos": ranking_custos_fixos,
        "alertasVariacao": [], # Pode ser implementado posteriormente se desejar
        "breakdownCategorias": {} # Pode ser preenchido se necessário
    }

# --- [FUNÇÃO ATUALIZADA V5.5] ---
# Agora busca Metas E Orçamento
# ---
# ====================================================================
# PASSO 8: ANÁLISE COMPARATIVA (PERIODOS ANTERIORES)
# ====================================================================
def analisar_fluxo_de_caixa_comparativo(df_atual, df_anterior, user_id=None, app=None, period_name=None):
    # 1. Executa a análise base. 
    # Agora analise_atual['kpis']['receitaTotal'] é um DICT, não um número.
    analise_atual = analisar_fluxo_de_caixa(df_atual, saldo_inicial=0.0, user_id=user_id, app=app)
    analise_anterior = analisar_fluxo_de_caixa(df_anterior, saldo_inicial=0.0, user_id=user_id, app=app)

    kpis_atuais = analise_atual.get("kpis", {})
    kpis_anteriores = analise_anterior.get("kpis", {})

    mapa_metas = {}
    mapa_orcamento = {}
    
    if user_id and app and period_name:
        with app.app_context():
            try:
                from models import Meta, Orcamento # Garanta que os modelos estão acessíveis
                metas_db = Meta.query.filter_by(user_id=user_id, period=period_name).all()
                mapa_metas = {meta.kpi_name: meta.target_value for meta in metas_db}
                
                orcamentos_db = Orcamento.query.filter_by(user_id=user_id, period=period_name).all()
                mapa_orcamento = {item.item_name: item.budget_value for item in orcamentos_db}
            except Exception as e:
                print(f"--- [COMPARATIVO] Erro ao carregar Metas/Orcamento: {e} ---")

    def _calculate_percentage_change(current, previous):
        # Garante que estamos lidando com números nas operações matemáticas
        curr_num = current if isinstance(current, (int, float)) else current.get("current", 0)
        prev_num = previous if isinstance(previous, (int, float)) else previous.get("current", 0)
        
        if prev_num is None or prev_num == 0:
            return 1.0 if curr_num != 0 else 0.0
        return (curr_num - prev_num) / abs(prev_num)

    def _build_comparative_kpi(kpi_key):
        # ACESSO SEGURO: Extraímos o valor numérico de dentro do dicionário retornado
        current_data = kpis_atuais.get(kpi_key, {"current": 0})
        previous_data = kpis_anteriores.get(kpi_key, {"current": 0})
        
        # Se for um dicionário (novo padrão), pega o 'current'. Se for número (velho), usa direto.
        current_val = current_data.get("current", 0) if isinstance(current_data, dict) else current_data
        previous_val = previous_data.get("current", 0) if isinstance(previous_data, dict) else previous_data
        
        return {
            "current": current_val,
            "change": _calculate_percentage_change(current_val, previous_val),
            "target": mapa_metas.get(kpi_key),
            "budget": mapa_orcamento.get(kpi_key)
        }

    # Reconstruímos o dicionário de KPIs garantindo que todas as chaves sejam processadas
    keys_to_process = set(list(kpis_atuais.keys()) + list(kpis_anteriores.keys()))
    kpis_final = {key: _build_comparative_kpi(key) for key in keys_to_process if key}

    analise_atual["kpis"] = kpis_final
    analise_atual["orcamento"] = mapa_orcamento
    
    return analise_atual
    # ====================================================================
    # --- [NOVO NÍVEL 10] FUNÇÃO DE CÁLCULO DO SCORE ---
    # ====================================================================
    # ====================================================================
# PASSO 9: LEADPYM SCORE (A NOTA DA SAÚDE FINANCEIRA)
# ====================================================================
    def calcular_leadpym_score(historico_kpis):
        """
        Avalia a saúde da empresa baseada nos KPIs.
        historico_kpis: Lista de objetos de KPIs (com 'current')
        """
        if not historico_kpis:
            return {"score": 0, "nota": "-", "analise": "Aguardando dados para avaliação."}

        # Extração de Médias (Usando os valores 'current' de cada mês no histórico)
        def get_avg(key):
            vals = [k.get(key, {}).get('current', 0) for k in historico_kpis if k.get(key)]
            return np.mean(vals) if vals else 0

        avg_lucro_op = get_avg('lucroOperacional')
        avg_custos_pess = get_avg('custosPessoais')
        avg_margem_pct = get_avg('percentMargemContribuicao')
        
        score = 0
        mensagens = []

        # 1. Lucratividade (40 pts)
        if avg_lucro_op > 0:
            score += 40
            mensagens.append("A operação é lucrativa.")
        else:
            mensagens.append("Alerta: Operação no prejuízo.")

        # 2. Disciplina do Sócio (30 pts)
        # Se o lucro op > 0 e a retirada (negativa) for menor que o lucro
        if avg_lucro_op > 0 and abs(avg_custos_pess) < avg_lucro_op:
            score += 30
            mensagens.append("Disciplina financeira do sócio detectada.")
        elif avg_lucro_op > 0:
            mensagens.append("Sócio retirando mais do que a empresa gera.")

        # 3. Eficiência de Margem (30 pts)
        if avg_margem_pct > 25:
            score += 30
            mensagens.append("Margem de contribuição excelente.")
        elif avg_margem_pct > 10:
            score += 15
            mensagens.append("Margem de contribuição em nível de atenção.")

        # Conversão para Nota
        faixas = [(90, "A+"), (80, "A"), (70, "B"), (60, "C"), (50, "D")]
        nota = "F"
        for limite, letra in faixas:
            if score >= limite:
                nota = letra
                break

        return {
            "score": int(score),
            "nota": nota,
            "analise": " ".join(mensagens)
        }

if __name__ == "__main__":
    print("Este é o script de análise. Ele deve ser chamado pela API em app.py.")