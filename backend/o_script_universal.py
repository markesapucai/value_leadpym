import pandas as pd
import json
import re
import numpy as np
from extensions import db 
from models import CategorizationRule, CategoryType, Meta, Orcamento
from datetime import timedelta

# Importa a nossa nova classe especialista do Passo 2
from services.financial_classifier import FinancialClassifier

try:
    from ai_handler import sugerir_categoria_ia, get_entity_from_ai, gerar_sumario_ia
except ImportError:
    print("AVISO: ai_handler.py não encontrado ou faltando funções. Fallbacks da IA não funcionarão.")
    sugerir_categoria_ia = None
    get_entity_from_ai = None
    gerar_sumario_ia = None

def gerar_retorno_vazio():
    """Retorna a estrutura padrão zerada mantendo o contrato esperado pelo Front"""
    kpi_template = {"current": 0, "target": None, "budget": None, "change": 0}
    return {
        "mesReferencia": "Período Indefinido",
        "kpis": {
            "entradasOperacionais": kpi_template, "entradasNaoOperacionais": kpi_template,
            "saidasOperacionais": kpi_template, "saidasNaoOperacionais": kpi_template,
            "custosFixos": kpi_template, "custosVariaveis": kpi_template,
            "impostos": kpi_template, "folhaPagamento": kpi_template, "taxasFinanceiras": kpi_template,
            "marketing": kpi_template, "softwareFerramentas": kpi_template, "infraestrutura": kpi_template,
            "retiradasSocios": kpi_template, "custosPessoais": kpi_template,
            "transferenciasInternas": kpi_template, "emprestimos": kpi_template, "investimentos": kpi_template,
            "saldoInicial": kpi_template, "saldoFinal": kpi_template, "geracaoCaixaOperacional": kpi_template,
            "lucroLiquido": kpi_template # Mantido para compatibilidade histórica do dashboard
        },
        "fluxoCaixaDiario": [],
        "rankingDespesas": [],
        "topFornecedores": [],
        "topClientes": [],
        "rawTransactions": [],
        "transacoesNaoCategorizadas": []
    }

def analisar_fluxo_de_caixa(transacoes_df, saldo_inicial=0.0, user_id=None, app=None):
    if transacoes_df is None or transacoes_df.empty:
        return gerar_retorno_vazio()

    # ====================================================================
    # PASSO 0: PADRONIZAÇÃO, LIMPEZA E CORREÇÃO DE SINAIS
    # ====================================================================
    # Força tudo para minúsculo para evitar KeyErrors
    transacoes_df.columns = [c.lower() for c in transacoes_df.columns]
    
    mapeamento_colunas = {
        'value': 'valor', 'valor': 'valor',
        'description': 'descricao', 'descrição': 'descricao',
        'category': 'categoria', 'categoria': 'categoria',
        'date': 'data', 'data': 'data',
        'entity': 'entidade', 'entidade': 'entidade'
    }
    transacoes_df = transacoes_df.rename(columns=mapeamento_colunas)

    if 'valor' not in transacoes_df.columns:
        cols_numericas = transacoes_df.select_dtypes(include=['number']).columns
        if not cols_numericas.empty:
            transacoes_df = transacoes_df.rename(columns={cols_numericas[0]: 'valor'})

    transacoes_df['valor'] = pd.to_numeric(transacoes_df['valor'], errors='coerce').fillna(0).round(2)
    transacoes_df['data'] = pd.to_datetime(transacoes_df['data'], errors='coerce')
    transacoes_df = transacoes_df.dropna(subset=['data']).sort_values(by='data')

    # Ajuste dinâmico de sinal matemático
    def ajustar_sinal(row):
        desc = str(row.get('descricao', '')).upper()
        val = row['valor']
        if "RECEBIDO" in desc or "RECEITA" in desc:
            return abs(val)
        if "ENVIADO" in desc or "PAGAMENTO" in desc or "COBRANCA" in desc:
            return -abs(val) if val > 0 else val
        return val

    transacoes_df['valor'] = transacoes_df.apply(ajustar_sinal, axis=1)

    # Identificação do Mês de Referência
    meses_ptbr = {
        1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril', 5: 'Maio', 6: 'Junho',
        7: 'Julho', 8: 'Agosto', 9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
    }
    mes_referencia = "Período Indefinido"
    if not transacoes_df.empty:
        ultima_data = transacoes_df['data'].iloc[-1]
        mes_referencia = f"{meses_ptbr[ultima_data.month]}/{ultima_data.year}"

    # ====================================================================
    # PASSO 1: CAMADA DE CLASSIFICAÇÃO INTELIGENTE (NOVO MOTOR + BANCO)
    # ====================================================================
    # Instancia nosso classificador baseado no JSON estratégico de 500 palavras
    classifier = FinancialClassifier()
    
    regras_usuario_db = {}
    if user_id and app:
        with app.app_context():
            # Carrega regras customizadas que o usuário salvou manualmente no painel
            regras_db = CategorizationRule.query.filter_by(user_id=user_id).all()
            regras_usuario_db = {regra.entity_name.upper(): regra.category for regra in regras_db}

    categorias_finais = []
    niveis_confianca = []
    pws_responsaveis = []

    for _, row in transacoes_df.iterrows():
        desc = str(row.get('descricao', '')).upper()
        entidade = str(row.get('entidade', '')).upper()
        valor = row['valor']
        
        # Prioridade 1: Regra customizada do usuário vinda do Banco de Dados
        if entidade in regras_usuario_db:
            categorias_finais.append(regras_usuario_db[entidade])
            niveis_confianca.append("MANUAL_USER")
            pws_responsaveis.append("Regra do Banco")
        elif desc in regras_usuario_db:
            categorias_finais.append(regras_usuario_db[desc])
            niveis_confianca.append("MANUAL_USER")
            pws_responsaveis.append("Regra do Banco")
        else:
            # Prioridade 2: Varredura de alta precisão no arquivo JSON
            res_json = classifier.classify_transaction(desc, valor)
            categorias_finais.append(res_json["categoria"])
            niveis_confianca.append(res_json["nivel_confianca"])
            pws_responsaveis.append(res_json["palavra_chave_responsavel"])

    transacoes_df['categoria_final'] = categorias_finais
    transacoes_df['nivel_confianca'] = niveis_confianca
    transacoes_df['palavra_chave_responsavel'] = pws_responsaveis

    # ====================================================================
    # PASSO 2: MENSURAÇÃO E AGREGAÇÃO DA NOVA ÁRVORE DE FLUXO
    # ====================================================================
    categorias_alvo = [
        "entradasOperacionais", "entradasNaoOperacionais", "saidasOperacionais", "saidasNaoOperacionais",
        "custosFixos", "custosVariaveis", "impostos", "folhaPagamento", "taxasFinanceiras",
        "marketing", "softwareFerramentas", "infraestrutura", "retiradasSocios", "custosPessoais",
        "transferenciasInternas", "emprestimos", "investimentos"
    ]
    
    # Monta a estrutura volumétrica aninhada para não quebrar o design do Front
    kpis_objeto = {cat: {"current": 0.0} for cat in categorias_alvo}

    for cat in categorias_alvo:
        soma = transacoes_df[transacoes_df['categoria_final'] == cat]['valor'].sum()
        kpis_objeto[cat]["current"] = round(float(abs(soma)), 2)

    # Consolidação matemática de fechamento de caixa real
    total_entradas = transacoes_df[transacoes_df['valor'] > 0]['valor'].sum()
    total_saidas = transacoes_df[transacoes_df['valor'] < 0]['valor'].sum()
    lucro_liquido_real = total_entradas + total_saidas

    kpis_objeto["saldoInicial"] = {"current": round(float(saldo_inicial), 2)}
    kpis_objeto["saldoFinal"] = {"current": round(float(saldo_inicial + lucro_liquido_real), 2)}
    kpis_objeto["lucroLiquido"] = {"current": round(float(lucro_liquido_real), 2)}

    # Geração de Caixa Operacional pura
    custos_operacionais_total = sum([
        kpis_objeto["saidasOperacionais"]["current"], kpis_objeto["custosFixos"]["current"],
        kpis_objeto["custosVariaveis"]["current"], kpis_objeto["impostos"]["current"],
        kpis_objeto["folhaPagamento"]["current"], kpis_objeto["taxasFinanceiras"]["current"],
        kpis_objeto["marketing"]["current"], kpis_objeto["softwareFerramentas"]["current"],
        kpis_objeto["infraestrutura"]["current"]
    ])
    kpis_objeto["geracaoCaixaOperacional"] = {
        "current": round(float(kpis_objeto["entradasOperacionais"]["current"] - custos_operacionais_total), 2)
    }

    # ====================================================================
    # PASSO 3: RANKINGS E AGRUPAMENTOS PARA GRÁFICOS DO PAINEL
    # ====================================================================
    df_despesas = transacoes_df[transacoes_df['valor'] < 0].copy()
    df_receitas = transacoes_df[transacoes_df['valor'] > 0].copy()

    def preparar_lista_ranking(df_origem, coluna_agrupadora):
        if df_origem.empty: return []
        return (df_origem.groupby(coluna_agrupadora)['valor']
                .sum().abs().sort_values(ascending=False).head(5)
                .reset_index().values.tolist())

    ranking_despesas = preparar_lista_ranking(df_despesas, 'categoria_final')
    top_fornecedores = preparar_lista_ranking(df_despesas, 'entidade' if 'entidade' in df_despesas.columns else 'descricao')
    top_clientes = preparar_lista_ranking(df_receitas, 'entidade' if 'entidade' in df_receitas.columns else 'descricao')

    # ====================================================================
    # PASSO 4: FLUXO DE CAIXA DIÁRIO E PROJEÇÃO MATEMÁTICA DE 30 DIAS
    # ====================================================================
    fluxo_caixa_diario_data = []
    if not transacoes_df.empty:
        fluxo_diario = transacoes_df.groupby(transacoes_df['data'].dt.date)['valor'].sum()
        saldo_diario = (fluxo_diario.cumsum() + saldo_inicial).round(2)
        
        historico_data = [
            {'data': data.strftime('%d/%m'), 'saldo': float(saldo)}
            for data, saldo in saldo_diario.items()
        ]
        
        data_max = transacoes_df['data'].max()
        data_min = transacoes_df['data'].min()
        dias_periodo = max((data_max - data_min).days, 1)
        media_liquida_diaria = lucro_liquido_real / dias_periodo
        
        projecao_data = []
        ultimo_saldo = float(saldo_diario.iloc[-1])
        for i in range(1, 31):
            nova_data = data_max + timedelta(days=i)
            valor_projetado = round(float(ultimo_saldo + (i * media_liquida_diaria)), 2)
            projecao_data.append({
                'data': nova_data.strftime('%d/%m'),
                'saldo_projetado': valor_projetado
            })
        
        if historico_data:
            historico_data[-1]['saldo_projetado'] = historico_data[-1]['saldo']
        fluxo_caixa_diario_data = historico_data + projecao_data

    # ====================================================================
    # PASSO 5: FILA DE TRIAGEM E CORREÇÃO (FALLBACK DE IA)
    # ====================================================================
    df_pendentes = transacoes_df[transacoes_df['nivel_confianca'] == "NENHUMA"].copy()
    df_pendentes_unicos = df_pendentes.drop_duplicates(subset=['descricao'])
    
    lista_nao_categorizadas = []
    for _, row in df_pendentes_unicos.iterrows():
        sugestao = None
        if sugerir_categoria_ia:
            sugestao = sugerir_categoria_ia(row.get('descricao', ''), categorias_alvo)
        
        item_dict = row.replace({np.nan: None}).to_dict()
        item_dict['suggestedCategory'] = sugestao
        lista_nao_categorizadas.append(item_dict)

    raw_transactions_list = transacoes_df.replace({np.nan: None}).to_dict('records')

    return {
        "mesReferencia": mes_referencia,
        "kpis": kpis_objeto,
        "rankingDespesas": ranking_despesas,
        "topFornecedores": top_fornecedores,
        "topClientes": top_clientes,
        "fluxoCaixaDiario": fluxo_caixa_diario_data,
        "transacoesNaoCategorizadas": lista_nao_categorizadas,
        "rawTransactions": raw_transactions_list
    }

# ====================================================================
# PASSO 6: ANÁLISE COMPARATIVA DE METAS E ORÇAMENTOS DO BANCO
# ====================================================================
def analisar_fluxo_de_caixa_comparativo(df_atual, df_anterior, user_id=None, app=None, period_name=None):
    analise_atual = analisar_fluxo_de_caixa(df_atual, saldo_inicial=0.0, user_id=user_id, app=app)
    analise_anterior = analisar_fluxo_de_caixa(df_anterior, saldo_inicial=0.0, user_id=user_id, app=app)

    kpis_atuais = analise_atual.get("kpis", {})
    kpis_anteriores = analise_anterior.get("kpis", {})

    mapa_metas = {}
    mapa_orcamento = {}
    
    if user_id and app and period_name:
        with app.app_context():
            try:
                metas_db = Meta.query.filter_by(user_id=user_id, period=period_name).all()
                mapa_metas = {meta.kpi_name: meta.target_value for meta in metas_db}
                
                orcamentos_db = Orcamento.query.filter_by(user_id=user_id, period=period_name).all()
                mapa_orcamento = {item.item_name: item.budget_value for item in orcamentos_db}
            except Exception as e:
                print(f"[COMPARATIVO] Erro ao carregar Metas/Orçamentos do Banco: {e}")

    def _calculate_percentage_change(current_val, previous_val):
        if previous_val is None or previous_val == 0:
            return 1.0 if current_val != 0 else 0.0
        return (current_val - previous_val) / abs(previous_val)

    kpis_final = {}
    todas_chaves = set(list(kpis_atuais.keys()) + list(kpis_anteriores.keys()))

    for key in todas_chaves:
        if not key: continue
        current_data = kpis_atuais.get(key, {"current": 0.0})
        previous_data = kpis_anteriores.get(key, {"current": 0.0})
        
        current_val = current_data.get("current", 0.0)
        previous_val = previous_data.get("current", 0.0)
        
        kpis_final[key] = {
            "current": current_val,
            "change": _calculate_percentage_change(current_val, previous_val),
            "target": mapa_metas.get(key),
            "budget": mapa_orcamento.get(key)
        }

    analise_atual["kpis"] = kpis_final
    analise_atual["orcamento"] = mapa_orcamento
    return analise_atual

# ====================================================================
# PASSO 7: NOTA DE SAÚDE FINANCEIRA (LEADPYM SCORE)
# ====================================================================
def calcular_leadpym_score(historico_kpis):
    if not historico_kpis:
        return {"score": 0, "nota": "-", "analise": "Aguardando dados estruturados para avaliação de fluxo."}

    def get_avg(key):
        vals = [k.get(key, {}).get('current', 0) for k in historico_kpis if k.get(key)]
        return np.mean(vals) if vals else 0

    avg_caixa_op = get_avg('geracaoCaixaOperacional')
    avg_retiradas = get_avg('retiradasSocios')
    
    score = 0
    mensagens = []

    # 1. Geração de Caixa Operacional Positiva (50 pts)
    if avg_caixa_op > 0:
        score += 50
        mensagens.append("A empresa possui geração de caixa operacional saudável.")
    else:
        mensagens.append("Alerta: A operação principal consome mais caixa do que gera.")

    # 2. Blindagem de Retiradas de Sócios (50 pts)
    if avg_caixa_op > 0 and abs(avg_retiradas) < avg_caixa_op:
        score += 50
        mensagens.append("Excelente disciplina: retiradas dos sócios estão protegidas pelo caixa gerado.")
    elif avg_caixa_op > 0:
        mensagens.append("Risco operacional: As retiradas dos sócios superam a capacidade de geração do negócio.")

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
    print("Mecanismo especialista integrado rodando perfeitamente.")