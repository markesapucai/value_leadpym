import pandas as pd
import json

def analisar_fluxo_de_caixa(transacoes_df):
    """
    Recebe um DataFrame padronizado de transações e retorna um dicionário
    com as principais métricas financeiras para o dashboard.
    """
    
    # --- 1. Preparação dos Dados ---
    transacoes_df['Data'] = pd.to_datetime(transacoes_df['Data'], format='%d/%m/%Y')
    transacoes_df['Valor'] = pd.to_numeric(transacoes_df['Valor'])

    # --- 2. Cálculo dos KPIs Principais ---
    receita_total = transacoes_df[transacoes_df['Valor'] > 0]['Valor'].sum()
    despesa_total = transacoes_df[transacoes_df['Valor'] < 0]['Valor'].sum()
    lucro_liquido = receita_total + despesa_total

    # --- 3. Análise das Despesas por Categoria (Top 5) ---
    despesas = transacoes_df[transacoes_df['Valor'] < 0].copy()
    despesas['Valor'] = despesas['Valor'].abs()
    
    ranking_despesas = despesas.groupby('Categoria')['Valor'].sum().sort_values(ascending=False).head(5)

    # --- 4. Análise de Lucratividade por Produto/Serviço ---
    transacoes_produto = transacoes_df.dropna(subset=['Produto/Serviço Associado'])
    
    lucratividade_produto = {}
    if not transacoes_produto.empty:
        resultado_produto = transacoes_produto.groupby('Produto/Serviço Associado')['Valor'].sum()
        lucratividade_produto = resultado_produto.to_dict()

    # --- 5. Montagem do Resultado Final para o Dashboard ---
    dashboard_data = {
        "kpis": {
            "receitaTotal": round(float(receita_total), 2),              # <-- CORREÇÃO
            "despesaTotal": round(float(abs(despesa_total)), 2),       # <-- CORREÇÃO
            "lucroLiquido": round(float(lucro_liquido), 2)               # <-- CORREÇÃO
        },
        "rankingDespesas": {categoria: round(float(valor), 2) for categoria, valor in ranking_despesas.items()}, # <-- CORREÇÃO
        "lucratividadePorProduto": {produto: round(float(lucro), 2) for produto, lucro in lucratividade_produto.items()} # <-- CORREÇÃO
    }
    
    return dashboard_data

# --- Bloco de Execução Principal (Para Testar Nosso Script) ---
if __name__ == "__main__":
    
    dados_exemplo = {
        'Data': ['01/09/2025', '02/09/2025', '02/09/2025', '03/09/2025', '05/09/2025', '10/09/2025', '15/09/2025', '20/09/2025'],
        'Descrição': ['Venda Consultoria SEO', 'Compra de matéria-prima', 'Almoço equipe', 'Pagamento de Aluguel', 'Venda Produto B', 'Impulsionamento Instagram', 'Pagamento fornecedor matéria-prima', 'Recebimento Freelance'],
        'Valor': [5000, -450, -120, -2000, 1500, -300, -800, 2500],
        'Categoria': ['Receita com Serviços', 'Fornecedores', 'Despesas Administrativas', 'Despesas Fixas', 'Receita com Vendas', 'Marketing', 'Fornecedores', 'Receita com Serviços'],
        'Produto/Serviço Associado': ['Consultoria de SEO', 'Produto B', None, None, 'Produto B', None, 'Produto B', 'Freelance Web']
    }
    
    df_exemplo = pd.DataFrame(dados_exemplo)
    
    print(">>> Iniciando a análise do LeadPym...")
    print("-" * 30)
    
    resultado_analise = analisar_fluxo_de_caixa(df_exemplo)
    
    print(json.dumps(resultado_analise, indent=4, ensure_ascii=False))