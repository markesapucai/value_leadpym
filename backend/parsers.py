'''import pandas as pd

# MUDANÇA: Renomeamos a função para ser mais específica
def parse_extrato_banco_do_brasil_pf(caminho_do_arquivo):
    """
    Lê uma planilha Excel (.xlsx) de extrato do Banco do Brasil PF e a transforma
    em um DataFrame padronizado para o sistema LeadPym.
    """
    try:
        # MUDANÇA AQUI: Trocamos read_csv por read_excel
        df_banco = pd.read_excel(caminho_do_arquivo)
    except Exception as e:
        print(f"Erro ao ler a planilha Excel: {e}")
        print("Verifique se o arquivo está na pasta correta e não está corrompido.")
        return None

    # --- 1. Mapeamento e Limpeza das Colunas ---
    
    df_limpo = pd.DataFrame()
    df_limpo['Data'] = df_banco['Data']
    df_limpo['Descrição'] = df_banco['Lançamento'] + ' - ' + df_banco['Detalhes'].fillna('')
    
    # --- 2. A Lógica do Valor ---
    
    df_banco['Valor'] = df_banco['Valor'].astype(str).str.replace('.', '', regex=False).str.replace(',', '.', regex=False)
    df_banco['Valor'] = pd.to_numeric(df_banco['Valor'])
    
    def ajustar_valor(row):
        # Assumindo que 'D' = Débito e 'C' = Crédito
        if row['Tipo Lançamento'].upper() == 'D':
            return -row['Valor']
        return row['Valor']

    df_limpo['Valor'] = df_banco.apply(ajustar_valor, axis=1)
    
    # --- 3. Criação das Colunas Faltantes ---
    df_limpo['Categoria'] = None
    df_limpo['Produto/Serviço Associado'] = None
    
    print(">>> Parser de Planilha (.xlsx) executado com sucesso!")
    return df_limpo

# --- Bloco de Execução Principal (Para Testar o Parser) ---
if __name__ == "__main__":
    
    # MUDANÇA: Agora apontamos para um arquivo .xlsx
    caminho_para_o_extrato = 'extrato_exemplo.xlsx'
    
    # MUDANÇA: Chamamos a nova função
    df_processado = parse_extrato_banco_do_brasil_pf(caminho_para_o_extrato)
    
    if df_processado is not None:
        print("\nResultado da Limpeza da Planilha:")
        print(df_processado)
        
'''

# parsers.py - VERSÃO DEFINITIVA
import pandas as pd

def parse_extrato_banco_do_brasil_pf(caminho_do_arquivo):
    try:
        # 1. Lê a planilha a partir da primeira linha (header=0)
        df_banco = pd.read_excel(caminho_do_arquivo, header=0)

        # 2. Remove linhas que não são transações (como "Saldo")
        df_banco = df_banco.dropna(subset=['Data', 'Lançamento'])
        df_banco = df_banco[~df_banco['Lançamento'].str.contains('Saldo', na=False)]
        df_banco = df_banco[df_banco['Data'] != '00/00/0000']
        
        # Linha de depuração para vermos quantas linhas sobraram após a limpeza
        print(f"Encontradas {len(df_banco)} transações após a limpeza inicial.")
        if df_banco.empty:
            return None

    except Exception as e:
        print(f"Erro ao ler ou limpar a planilha: {e}")
        return None

    # 3. Mapeamento das colunas
    df_limpo = pd.DataFrame()
    df_limpo['Data'] = df_banco['Data']
    df_limpo['Descrição'] = df_banco['Lançamento'] + ' - ' + df_banco['Detalhes'].fillna('')
    
    # 4. LÓGICA DE VALOR CORRIGIDA (A PARTE MAIS IMPORTANTE)
    # Primeiro, converte a coluna para texto (string) para garantir que podemos usar '.str'
    # Depois, removemos o ponto de milhar (se houver) e trocamos a vírgula do decimal por um ponto.
    valores_texto = df_banco['Valor'].astype(str).str.replace('.', '', regex=False).str.replace(',', '.', regex=False)
    
    # Agora, convertemos o texto corrigido para número. 'coerce' transforma erros em 'NaN' (Not a Number)
    df_limpo['Valor'] = pd.to_numeric(valores_texto, errors='coerce')
    
    # 5. Criação das Colunas Faltantes
    df_limpo['Categoria'] = None
    df_limpo['Produto/Serviço Associado'] = None
    
    # 6. Limpeza final: remove qualquer linha que possa ter falhado na conversão do valor
    df_limpo = df_limpo.dropna(subset=['Valor'])
    
    print(f"Retornando {len(df_limpo)} transações válidas após o processamento completo.")
    return df_limpo

# ... (o if __name__ == "__main__": continua igual) ...
if __name__ == "__main__":
    caminho_para_o_extrato = 'extrato_exemplo.xlsx'
    df_processado = parse_extrato_banco_do_brasil_pf(caminho_para_o_extrato)
    if df_processado is not None:
        print("\nResultado da Limpeza da Planilha:")
        print(df_processado)