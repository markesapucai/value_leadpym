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
    linhas_com_data_invalida = df_banco[pd.to_datetime(df_banco['data'], errors='coerce', dayfirst=True).isna()]
    for index in linhas_com_data_invalida.index:
        avisos.append(f"Linha {index + 2}: Data '{df_banco.loc[index, 'data']}' é inválida e foi ignorada.")
    df_limpo['Data'] = pd.to_datetime(df_banco['data'], errors='coerce', dayfirst=True)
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
        df_banco = pd.read_excel(caminho_do_arquivo, header=0)
        total_linhas_inicial = len(df_banco)

        if df_banco.empty:
            return None, ["Erro Crítico: A planilha enviada está completamente vazia."]

        df_banco.columns = df_banco.columns.str.lower().str.strip()

        if 'tipo de lançamento' in df_banco.columns:
            df_banco = df_banco.rename(columns={'tipo de lançamento': 'tipo_lancamento'})

        colunas_necessarias = ['data', 'lançamento', 'valor', 'tipo_lancamento']
        for coluna in colunas_necessarias:
            if coluna not in df_banco.columns:
                return None, [f"Erro Crítico: A coluna obrigatória '{coluna}' não foi encontrada."]
        
    except Exception as e:
        return None, [f"Erro Crítico ao ler a planilha: {e}"]

    linhas_validas = []
    for index, row in df_banco.iterrows():
        linha_num = index + 2
        
        data = pd.to_datetime(row['data'], errors='coerce', dayfirst=True)
        if pd.isna(data):
            avisos.append(f"Aviso: Linha {linha_num} ignorada - Formato de data inválido ('{row['data']}').")
            continue

        try:
            valor_numerico = float(row['valor'])
            tipo_lancamento_str = str(row['tipo_lancamento']).lower()

            # --- LÓGICA CORRIGIDA AQUI ---
            if 'despesa' in tipo_lancamento_str:
                valor_final = -abs(valor_numerico) # Força a ser negativo
            elif 'receita' in tipo_lancamento_str:
                valor_final = abs(valor_numerico)  # Força a ser positivo
            else:
                avisos.append(f"Aviso: Linha {linha_num} ignorada - Tipo de lançamento desconhecido ('{row['tipo_lancamento']}').")
                continue # Pula para a próxima linha

        except (ValueError, TypeError):
            avisos.append(f"Aviso: Linha {linha_num} ignorada - Valor não numérico ('{row['valor']}').")
            continue

        linha_processada = {
            'Data': data,
            'lançamento': row['lançamento'],
            'detalhes': row.get('detalhes'),
            'Valor': valor_final,
            'Categoria': row.get('categoria'),
            'Produto/Serviço Associado': row.get('produto/serviço associado')
        }
        linhas_validas.append(linha_processada)

    if not linhas_validas:
        avisos.insert(0, "Nenhuma transação válida foi encontrada após a limpeza completa.")
        return None, avisos

    df_limpo = pd.DataFrame(linhas_validas)
    
    avisos.insert(0, f"Processamento concluído. {len(df_limpo)} de {total_linhas_inicial} transações foram importadas com sucesso.")
    return df_limpo, avisos