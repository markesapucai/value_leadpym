# parsers.py - VERSÃO COM RELATÓRIO DE ERROS E CASE-INSENSITIVE
import pandas as pd
import numpy as np
import os

def parse_universal_extrato(caminho_do_arquivo: str, mapeamento_colunas: dict) -> tuple:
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
    # --- O NOVO CONVERSOR DE MOEDA INTELIGENTE V2 ---
    def converter_valor(valor_str):
        if pd.isna(valor_str):
            return np.nan

        s = str(valor_str).strip().replace('R$', '').strip()
        if not s:
            return np.nan

        # Encontra a posição do último ponto e da última vírgula
        last_dot = s.rfind('.')
        last_comma = s.rfind(',')

        # Caso 1: Formato Brasileiro (ex: 1.234,56) -> a vírgula é o decimal
        if last_comma > last_dot:
            s = s.replace('.', '').replace(',', '.')
        # Caso 2: Formato Americano/Padrão (ex: 1,234.56) -> o ponto é o decimal
        elif last_dot > last_comma:
            s = s.replace(',', '')
        # Caso 3: Formatos simples (ex: 1234 ou 1234,56)
        else:
            s = s.replace(',', '.')

        try:
            # Tenta converter o número limpo para float
            valor_numerico = float(s)
            # Bônus: Lida com valores negativos em parênteses, comum em contabilidade
            if '(' in str(valor_str) and ')' in str(valor_str):
                valor_numerico = -abs(valor_numerico)
            return valor_numerico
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