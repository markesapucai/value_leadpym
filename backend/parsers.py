# parsers.py - VERSÃO COM RELATÓRIO DE ERROS E CASE-INSENSITIVE
import pandas as pd
import numpy as np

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

def parse_universal_extrato(caminho_do_arquivo: str, mapeamento_colunas: dict) -> tuple:
    """
    Usa um mapeamento de colunas fornecido pela IA para processar qualquer extrato.
    Retorna um DataFrame limpo e uma lista de avisos.
    """
    avisos = []
    try:
        df_banco = pd.read_excel(caminho_do_arquivo, header=0)
        total_linhas_inicial = len(df_banco)

        if df_banco.empty:
            return None, ["Erro Crítico: A planilha enviada está completamente vazia."]

        # Validação: Verificar se as colunas que a IA mapeou realmente existem na planilha
        colunas_mapeadas = list(mapeamento_colunas.values())
        if any(isinstance(i, list) for i in colunas_mapeadas): # Lida com o caso de ['Débito', 'Crédito']
            colunas_mapeadas_flat = []
            for item in colunas_mapeadas:
                if isinstance(item, list):
                    colunas_mapeadas_flat.extend(item)
                else:
                    colunas_mapeadas_flat.append(item)
            colunas_mapeadas = colunas_mapeadas_flat
        
        for coluna_necessaria in colunas_mapeadas:
            if coluna_necessaria not in df_banco.columns:
                return None, [f"Erro Crítico: A IA identificou a coluna '{coluna_necessaria}', mas ela não foi encontrada na planilha."]

    except Exception as e:
        return None, [f"Erro Crítico ao ler a planilha: {e}"]

    linhas_validas = []
    for index, row in df_banco.iterrows():
        linha_num = index + 2
        
        try:
            # --- Tradução usando o mapa da IA ---
            data_str = row[mapeamento_colunas['data']]
            descricao_str = row[mapeamento_colunas['descricao']]

            # Lógica inteligente para o valor, baseada na resposta da IA
            if mapeamento_colunas.get('tipo_valor') == 'separado':
                col_debito, col_credito = mapeamento_colunas['valor']
                valor_debito = pd.to_numeric(row[col_debito], errors='coerce')
                valor_credito = pd.to_numeric(row[col_credito], errors='coerce')
                
                if pd.notna(valor_debito) and valor_debito != 0:
                    valor_final = -abs(valor_debito)
                elif pd.notna(valor_credito) and valor_credito != 0:
                    valor_final = abs(valor_credito)
                else:
                    valor_final = 0 # ou pode ser None para descartar a linha
            else:
                valor_final = pd.to_numeric(row[mapeamento_colunas['valor']], errors='coerce')

            data = pd.to_datetime(data_str, errors='coerce', dayfirst=True)

            # --- Validação dos dados traduzidos ---
            if pd.isna(data):
                avisos.append(f"Aviso: Linha {linha_num} ignorada - Data inválida ('{data_str}').")
                continue
            if pd.isna(valor_final):
                avisos.append(f"Aviso: Linha {linha_num} ignorada - Valor inválido.")
                continue

            # Se tudo estiver ok, adiciona à lista de linhas válidas
            linha_processada = {
                'Data': data,
                'lançamento': descricao_str, # Usando a descrição como o 'lançamento' principal
                'detalhes': descricao_str, # Opcional, podemos pedir pra IA no futuro
                'Valor': valor_final,
                'Categoria': None, # Categoria virá da análise posterior
                'Produto/Serviço Associado': None
            }
            linhas_validas.append(linha_processada)

        except Exception as e:
            avisos.append(f"Aviso: Linha {linha_num} ignorada devido a um erro inesperado: {e}")
            continue

    if not linhas_validas:
        avisos.insert(0, "Nenhuma transação válida foi encontrada após a limpeza completa.")
        return None, avisos

    df_limpo = pd.DataFrame(linhas_validas)
    
    avisos.insert(0, f"Processamento concluído. {len(df_limpo)} de {total_linhas_inicial} transações foram importadas com sucesso.")
    return df_limpo, avisos