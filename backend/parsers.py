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

# parsers.py - VERSÃO COM RELATÓRIO DE ERROS E CASE-INSENSITIVE
import pandas as pd

def parse_extrato_banco_do_brasil_pf(caminho_do_arquivo):
    avisos = [] # Lista para guardar os problemas encontrados
    try:
        header_row = 0 
        df_banco = pd.read_excel(caminho_do_arquivo, header=header_row)

        # --- MELHORIA 1: TORNANDO CASE-INSENSITIVE ---
        # Converte todos os nomes de colunas para minúsculo e remove espaços extras
        df_banco.columns = df_banco.columns.str.lower().str.strip()

        # Agora, checamos pelos nomes em minúsculo
        colunas_necessarias = ['data', 'lançamento', 'valor']
        for coluna in colunas_necessarias:
            if coluna not in df_banco.columns:
                return None, [f"Erro Crítico: A coluna obrigatória '{coluna}' não foi encontrada."]

    except Exception as e:
        return None, [f"Erro Crítico ao ler a planilha: {e}"]

    # --- MELHORIA 2: REPORTANDO LINHAS IGNORADAS ---
    total_linhas_inicial = len(df_banco)
    
    # Validação de Datas
    linhas_com_data_invalida = df_banco[pd.to_datetime(df_banco['data'], format='%d/%m/%Y', errors='coerce').isna()]
    for index in linhas_com_data_invalida.index:
        avisos.append(f"Linha {index + 2}: Data '{df_banco.loc[index, 'data']}' é inválida e foi ignorada.")
    df_banco['data'] = pd.to_datetime(df_banco['data'], format='%d/%m/%Y', errors='coerce')
    df_banco = df_banco.dropna(subset=['data'])

    # Limpeza de linhas de 'Saldo'
    df_banco = df_banco[~df_banco['lançamento'].str.contains('saldo', na=False, case=False)]
    
    # Validação de Valores
    valores_texto = (df_banco['valor'].astype(str)
                     .str.replace('R$', '', regex=False).str.strip()
                     .str.replace('.', '', regex=False).str.replace(',', '.', regex=False))
    
    df_banco['valor_numerico'] = pd.to_numeric(valores_texto, errors='coerce')
    linhas_com_valor_invalido = df_banco[df_banco['valor_numerico'].isna()]
    for index in linhas_com_valor_invalido.index:
        avisos.append(f"Linha {index + 2}: Valor '{df_banco.loc[index, 'valor']}' é inválido e foi ignorado.")
    df_banco = df_banco.dropna(subset=['valor_numerico'])
    
    if df_banco.empty:
        avisos.append("Nenhuma transação válida foi encontrada após a limpeza completa.")
        return None, avisos

    # Mapeamento Final
    df_limpo = pd.DataFrame()
    df_limpo['Data'] = df_banco['data']
    df_limpo['Descrição'] = df_banco['lançamento'] + ' - ' + df_banco.get('detalhes', pd.Series(index=df_banco.index, dtype=str)).fillna('')
    df_limpo['Valor'] = df_banco['valor_numerico']
    df_limpo['Categoria'] = None
    df_limpo['Produto/Serviço Associado'] = None
    
    avisos.insert(0, f"Processamento concluído. {len(df_limpo)} de {total_linhas_inicial} transações foram importadas com sucesso.")
    return df_limpo, avisos

def parse_extrato_sorveteria(caminho_do_arquivo):
    avisos = []
    try:
        # 1. Lê a planilha. O cabeçalho está na primeira linha (header=0).
        df_banco = pd.read_excel(caminho_do_arquivo, header=0)
        df_banco.columns = df_banco.columns.str.lower().str.strip() # Padroniza colunas

        # Renomeia 'tipo de lançamento' para um nome mais fácil de usar
        if 'tipo de lançamento' in df_banco.columns:
            df_banco = df_banco.rename(columns={'tipo de lançamento': 'tipo_lancamento'})

        colunas_necessarias = ['data', 'lançamento', 'valor', 'tipo_lancamento']
        for coluna in colunas_necessarias:
            if coluna not in df_banco.columns:
                return None, [f"Erro Crítico: A coluna obrigatória '{coluna}' não foi encontrada."]
        
        total_linhas_inicial = len(df_banco)

    except Exception as e:
        return None, [f"Erro Crítico ao ler a planilha: {e}"]

    # 2. Lógica de Valor para este formato específico
    # Os valores já estão em formato numérico, mas as despesas precisam ser negativadas.
    def ajustar_valor_sorveteria(row):
        valor = pd.to_numeric(row['valor'], errors='coerce')
        if pd.isna(valor):
            return None
        if 'despesa' in str(row['tipo_lancamento']).lower():
            return -abs(valor) # Garante que a despesa seja negativa
        return abs(valor) # Garante que a receita seja positiva

    df_banco['valor_corrigido'] = df_banco.apply(ajustar_valor_sorveteria, axis=1)
    df_banco = df_banco.dropna(subset=['valor_corrigido']) # Remove linhas onde o valor falhou

    # 3. Mapeamento
    df_limpo = pd.DataFrame()
    df_limpo['Data'] = pd.to_datetime(df_banco['data'], errors='coerce')
    df_limpo['Descrição'] = df_banco['lançamento']
    df_limpo['Valor'] = df_banco['valor_corrigido']
    # Se a planilha tiver a coluna 'categoria', nós a usamos. Senão, fica vazia.
    df_limpo['Categoria'] = df_banco.get('categoria', None) 
    df_limpo['Produto/Serviço Associado'] = df_banco.get('produto/serviço associado', None)
    
    df_limpo = df_limpo.dropna(subset=['Data'])

    avisos.insert(0, f"Processamento concluído. {len(df_limpo)} de {total_linhas_inicial} transações foram importadas.")
    return df_limpo, avisos