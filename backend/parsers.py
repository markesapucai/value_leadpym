# parsers.py - VERSÃO COM RELATÓRIO DE ERROS E CASE-INSENSITIVE
import pandas as pd
import numpy as np
import os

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
    Usa um mapeamento de colunas da IA para processar qualquer extrato (.xlsx ou .csv).
    Retorna um DataFrame limpo e uma lista de avisos.
    """
    avisos = []
    df_banco = None
    try:
        # --- LÓGICA DE LEITURA MULTI-FORMATO ---
        if caminho_do_arquivo.lower().endswith('.xlsx'):
            df_banco = pd.read_excel(caminho_do_arquivo, header=0, dtype=str)
        elif caminho_do_arquivo.lower().endswith('.csv'):
            # sep=None e engine='python' ajudam a detectar o separador (vírgula ou ponto e vírgula) automaticamente.
            df_banco = pd.read_csv(caminho_do_arquivo, header=0, dtype=str, sep=None, engine='python')
        else:
            return None, [f"Erro Crítico: Formato de arquivo não suportado para '{caminho_do_arquivo}'. Use .xlsx ou .csv."]
        
        # O resto do código continua daqui...
        total_linhas_inicial = len(df_banco)

        if df_banco.empty:
            return None, ["Erro Crítico: A planilha enviada está completamente vazia."]

        # Validação das colunas mapeadas pela IA (código continua o mesmo)
        colunas_mapeadas = list(mapeamento_colunas.values())
        if any(isinstance(i, list) for i in colunas_mapeadas):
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

    # --- O RESTO DA FUNÇÃO (conversão de valor, etc.) CONTINUA EXATAMENTE IGUAL ---
    def converter_valor(valor_br):
        if isinstance(valor_br, (int, float)):
            return valor_br if pd.notna(valor_br) else np.nan
        if not isinstance(valor_br, str):
            return np.nan
        s = valor_br.strip()
        if not s or s.lower() == 'nan':
            return np.nan
        s = s.replace('R$', '').strip()
        try:
            return float(s.replace('.', '').replace(',', '.'))
        except (ValueError, TypeError):
            return np.nan

    linhas_validas = []
    for index, row in df_banco.iterrows():
        linha_num = index + 2
        try:
            data_str = row[mapeamento_colunas['data']]
            descricao_str = row[mapeamento_colunas['descricao']]
            if mapeamento_colunas.get('tipo_valor') == 'separado':
                col_debito, col_credito = mapeamento_colunas['valor']
                valor_debito = converter_valor(row[col_debito])
                valor_credito = converter_valor(row[col_credito])
                if pd.notna(valor_debito) and valor_debito != 0:
                    valor_final = -abs(valor_debito)
                elif pd.notna(valor_credito) and valor_credito != 0:
                    valor_final = abs(valor_credito)
                else:
                    valor_final = np.nan
            else:
                valor_final = converter_valor(row[mapeamento_colunas['valor']])
            data = pd.to_datetime(data_str, errors='coerce', dayfirst=True)
            if pd.isna(data):
                avisos.append(f"Aviso: Linha {linha_num} no arquivo '{caminho_do_arquivo.split(os.sep)[-1]}' ignorada - Data inválida ('{data_str}').")
                continue
            if pd.isna(valor_final) or valor_final == 0:
                continue
            linha_processada = {
                'Data': data,
                'lançamento': str(descricao_str),
                'detalhes': str(descricao_str),
                'Valor': valor_final,
                'Categoria': None,
                'Produto/Serviço Associado': None
            }
            linhas_validas.append(linha_processada)
        except Exception as e:
            avisos.append(f"Aviso: Linha {linha_num} no arquivo '{caminho_do_arquivo.split(os.sep)[-1]}' ignorada por erro: {e}")
            continue

    if not linhas_validas:
        avisos.insert(0, f"Nenhuma transação válida encontrada no arquivo '{caminho_do_arquivo.split(os.sep)[-1]}'.")
        return None, avisos

    df_limpo = pd.DataFrame(linhas_validas)
    avisos.insert(0, f"Arquivo '{caminho_do_arquivo.split(os.sep)[-1]}': {len(df_limpo)} de {total_linhas_inicial} transações importadas.")
    return df_limpo, avisos