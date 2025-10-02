# o_script_universal.py - VERSÃO COM ANÁLISE DE FORNECEDORES/CLIENTES
import pandas as pd
import json
import re

# --- NOVA FUNÇÃO AUXILIAR ---
def extrair_entidade_v2(row):
    """
    Nova versão que prioriza a coluna 'Detalhes' para extrair a entidade.
    Ex: "Fornecedores - Compra de polpa" -> Entidade: "Fornecedores"
    """
    detalhes = str(row.get('detalhes', '')).lower().strip()
    lancamento = str(row.get('lançamento', '')).lower().strip()

    # Tenta extrair da coluna 'Detalhes' primeiro, que é mais específica
    if ' - ' in detalhes:
        # Pega a primeira parte antes do " - ", que geralmente é a entidade principal
        entidade = detalhes.split(' - ')[0]
        if len(entidade) > 2:
            return entidade.capitalize()

    # Se não conseguir, usa a lógica antiga na coluna 'Lançamento' como fallback
    PALAVRAS_IGNORADAS = {'de', 'do', 'da', 'pix', 'pagamento', 'pagto', 'compra', 'venda'}
    palavras = re.sub(r'[^a-zA-Z\s]', '', lancamento).split()
    for palavra in palavras:
        if palavra not in PALAVRAS_IGNORADAS and len(palavra) > 2:
            return palavra.capitalize()
            
    return "Desconhecido"


def analisar_fluxo_de_caixa(transacoes_df):
    transacoes_df['Data'] = pd.to_datetime(transacoes_df['Data'])
    transacoes_df['Valor'] = pd.to_numeric(transacoes_df['Valor'])

    transacoes_df['Entidade'] = transacoes_df.apply(extrair_entidade_v2, axis=1)

    # --- Cálculos de KPIs (sem alteração) ---
    receita_total = transacoes_df[transacoes_df['Valor'] > 0]['Valor'].sum()
    despesa_total = transacoes_df[transacoes_df['Valor'] < 0]['Valor'].sum()
    lucro_liquido = receita_total + despesa_total

    # --- Análise de Despesas por Categoria (sem alteração) ---
    despesas = transacoes_df[transacoes_df['Valor'] < 0].copy()
    ranking_despesas = pd.Series(dtype='float64') # Cria uma Series vazia como padrão
    if 'Categoria' in despesas.columns and not despesas['Categoria'].isnull().all():
        despesas['Valor'] = despesas['Valor'].abs()
        ranking_despesas = despesas.groupby('Categoria')['Valor'].sum().sort_values(ascending=False).head(5)

    # --- Análise de Lucratividade por Produto (sem alteração) ---
    lucratividade_produto = {}
    if 'Produto/Serviço Associado' in transacoes_df.columns:
        transacoes_produto = transacoes_df.dropna(subset=['Produto/Serviço Associado'])
        if not transacoes_produto.empty:
            resultado_produto = transacoes_produto.groupby('Produto/Serviço Associado')['Valor'].sum()
            lucratividade_produto = resultado_produto.to_dict()

    # --- NOVO: RANKING DE FORNECEDORES E CLIENTES ---
    # Top 5 Fornecedores (Maiores Saídas)
    df_despesas = transacoes_df[transacoes_df['Valor'] < 0]
    top_fornecedores = df_despesas.groupby('Entidade')['Valor'].sum().abs().sort_values(ascending=False).head(5)

    df_receitas = transacoes_df[transacoes_df['Valor'] > 0]
    top_clientes = df_receitas.groupby('Entidade')['Valor'].sum().sort_values(ascending=False).head(5)

    # --- Montagem do Resultado Final para o Dashboard (com os novos dados) ---
    def to_sorted_list(series):
        return series.reset_index().values.tolist()

    dashboard_data = {
        "kpis": {
            "receitaTotal": round(float(receita_total), 2),
            "despesaTotal": round(float(abs(despesa_total)), 2),
            "lucroLiquido": round(float(lucro_liquido), 2)
        },
        "rankingDespesas": to_sorted_list(ranking_despesas),
        "lucratividadePorProduto": to_sorted_list(pd.Series(lucratividade_produto)),
        "topFornecedores": to_sorted_list(top_fornecedores),
        "topClientes": to_sorted_list(top_clientes)
    }
    
    return dashboard_data

# ... (o if __name__ == "__main__": continua igual) ...
if __name__ == "__main__":
    # Adicione mais exemplos na sua simulação para testar a nova funcionalidade
    dados_exemplo = { #...
    }
    df_exemplo = pd.DataFrame(dados_exemplo)
    resultado_analise = analisar_fluxo_de_caixa(df_exemplo)
    print(json.dumps(resultado_analise, indent=4, ensure_ascii=False))