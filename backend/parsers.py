# Em: backend/parsers.py (VERSÃO FINAL E CONSOLIDADA)

import pandas as pd
import numpy as np
import re
import os

try:
    from ai_handler import get_entity_from_ai # Vamos criar essa função específica!
except ImportError:
    print("AVISO: ai_handler.py ou get_entity_from_ai não encontrado. O fallback da IA não funcionará.")
    get_entity_from_ai = None # Define como None se não puder importar

def extrair_entidade_hibrida(row):
    descricao = str(row.get('Descrição', '')).strip()
    if not descricao:
        return "Desconhecido"
    
    descricao_upper = descricao.upper()

    # --- TENTATIVA 1: LÓGICA REGEX (RÁPIDA E BARATA) ---
    # (A mesma lógica RegEx de antes)
    match_pix = re.search(r'PIX - (?:PARA|DE|QR CODE - .+? - CLIENTE):?\s*([A-Z\sÇÃÕÉÍÁÚÂÊÔ&]+?)(?: - CPF|\s*$)', descricao_upper)
    if match_pix:
        entidade_regex = match_pix.group(1).strip()
        if len(entidade_regex) > 2: return entidade_regex.title()

    match_card = re.search(r'COMPRA APROVADA NO SEU CARTAO FINAL \d+ EM ([\w\s.-]+?) NO VALOR', descricao_upper)
    if match_card:
        entidade_regex = match_card.group(1).strip()
        if len(entidade_regex) > 2: return entidade_regex.title()

    match_pagto = re.search(r'PAGTO (?:COBRANCA|CONTA|BOLETO) - (.+)', descricao_upper)
    if match_pagto:
        entidade_regex = match_pagto.group(1).strip()
        if len(entidade_regex) > 2: return entidade_regex.title()

    match_ted = re.search(r'(?:TED|TEF) \d+ - (.+?) -', descricao_upper)
    if match_ted:
        entidade_regex = match_ted.group(1).strip()
        if len(entidade_regex) > 2: return entidade_regex.title()

    palavras_chave_conhecidas = ['IFOOD', 'UBER', 'GOOGLE', 'FACEBOOK', 'SPOTIFY', 'NETFLIX', 'HUBSPOT', 'CANVA']
    for chave in palavras_chave_conhecidas:
        if chave in descricao_upper:
            return chave.title()

    # --- TENTATIVA 2: O "PORTEIRO INTELIGENTE" (SMART GATE) ---
    
    # Palavras que indicam uma descrição "complexa" que PRECISA de IA
    PALAVRAS_GATILHO_IA = ['PIX', 'TED', 'TEF', 'PAGTO', 'COBRANCA', 'CLIENTE', 'CPF', 'CNPJ', 'RECEBIDO DE', 'ENVIADO PARA']
    
    # Verificamos se alguma palavra-gatilho está na descrição
    precisa_de_ia = any(gatilho in descricao_upper for gatilho in PALAVRAS_GATILHO_IA)

    if precisa_de_ia and get_entity_from_ai:
        print(f"--- [IA Híbrida] RegEx falhou para descrição complexa: '{descricao}'. Tentando IA... ---")
        try:
            entidade_ia = get_entity_from_ai(descricao)
            if entidade_ia and entidade_ia.lower() != "desconhecido":
                print(f"--- [IA Híbrida] IA encontrou: '{entidade_ia}' ---")
                return entidade_ia.title()
            else:
                print(f"--- [IA Híbrida] IA não encontrou. Usando fallback simples. ---")
        except Exception as e:
            print(f"--- [IA Híbrida] ERRO ao chamar IA: {e}. Usando fallback simples. ---")
            # Se der 429 (quota), capturamos aqui e seguimos para o fallback
    
    # --- FALLBACK FINAL (SE REGEX E IA FALHAREM, OU SE A DESCRIÇÃO FOR "SIMPLES") ---
    # Para "Venda de milkshake" ou "Aluguel", o código vai pular a IA e vir direto para cá.
    
    fallback_final = descricao.title()
    
    # Limpa o fallback de lixo comum que a IA deveria ter pego
    fallback_final = fallback_final.replace("Pix Recebido - ", "").replace("Pix Enviado - ", "").replace("Pagto Cobranca - ", "")
    fallback_final = fallback_final[:60].strip() # Aumenta o limite para nomes mais longos

    return fallback_final if len(fallback_final) > 2 else "Desconhecido"

# --- FERRAMENTA DE EXTRAÇÃO DE ENTIDADE (JÁ ESTÁ PERFEITA) ---
def extrair_entidade_v4(row):
    # Garante que a coluna 'Descrição' exista antes de tentar acessá-la
    if 'Descrição' not in row or pd.isna(row['Descrição']):
        return "Descrição Ausente"
        
    descricao = str(row['Descrição']).upper()
    
    # Regras de extração (permanecem as mesmas)
    match_pix = re.search(r'PIX - (?:PARA|DE):\s*([A-Z\sÇÃÕÉÍÁÚÂÊÔ&]+)', descricao)
    if match_pix: return match_pix.group(1).strip().title()

    match_card = re.search(r'COMPRA APROVADA NO SEU CARTAO FINAL \d+ EM ([\w\s.-]+) NO VALOR', descricao)
    if match_card: return match_card.group(1).strip().title()

    match_pagto = re.search(r'PAGTO (?:COBRANCA|CONTA|BOLETO) - (.+)', descricao)
    if match_pagto: return match_pagto.group(1).strip().title()

    match_ted = re.search(r'(?:TED|TEF) \d+ - (.+?) -', descricao)
    if match_ted: return match_ted.group(1).strip().title()

    palavras_chave = ['IFOOD', 'UBER', 'GOOGLE', 'FACEBOOK', 'SPOTIFY', 'NETFLIX']
    for chave in palavras_chave:
        if chave in descricao: return chave.title()

    return descricao[:30].strip().title()

# --- FERRAMENTA DE CONVERSÃO DE VALOR (AGORA SERÁ USADA) ---
def _converter_valor_inteligente(valor_str):
    if pd.isna(valor_str): return np.nan
    s = str(valor_str).strip().replace('R$', '').strip()
    if not s: return np.nan
    
    last_dot = s.rfind('.')
    last_comma = s.rfind(',')

    if last_comma > last_dot: s = s.replace('.', '').replace(',', '.')
    elif last_dot > last_comma: s = s.replace(',', '')
    else: s = s.replace(',', '.')

    try:
        valor_numerico = float(re.sub(r'[^\d.-]', '', s))
        if '(' in str(valor_str) and ')' in str(valor_str):
            valor_numerico = -abs(valor_numerico)
        return valor_numerico
    except (ValueError, TypeError):
        return np.nan

# --- FUNÇÃO PRINCIPAL DE PARSE (COM O MOTOR NOVO INSTALADO) ---
def parse_universal_extrato(caminho_arquivo, mapeamento_colunas):
    avisos = []
    nome_arquivo = os.path.basename(caminho_arquivo)
    try:
        df = pd.read_excel(caminho_arquivo, dtype=str) if caminho_arquivo.lower().endswith('.xlsx') else pd.read_csv(caminho_arquivo, dtype=str, sep=None, engine='python', encoding='latin1')
        total_linhas_inicial = len(df)
        
        col_data = mapeamento_colunas.get('data')
        col_descricao = mapeamento_colunas.get('descricao')
        col_categoria = mapeamento_colunas.get('categoria')
        
        if not all([col_data, col_descricao]):
            return None, [f"Erro Crítico: A IA não conseguiu mapear as colunas de 'data' ou 'descricao'."]

        linhas_validas = []
        for index, row in df.iterrows():
            linha_num = index + 2 
            try:
                data_str = row[col_data]
                descricao_str = row[col_descricao]
                valor_final = np.nan

                if mapeamento_colunas.get('tipo_valor') == 'separado':
                    col_debito, col_credito = mapeamento_colunas['valor']
                    valor_debito = _converter_valor_inteligente(row.get(col_debito))
                    valor_credito = _converter_valor_inteligente(row.get(col_credito))
                    if pd.notna(valor_debito) and valor_debito != 0: valor_final = -abs(valor_debito)
                    elif pd.notna(valor_credito) and valor_credito != 0: valor_final = abs(valor_credito)
                else:
                    valor_final = _converter_valor_inteligente(row.get(mapeamento_colunas['valor']))
                
                data = pd.to_datetime(data_str, errors='coerce', dayfirst=True)
                if pd.isna(data):
                    avisos.append(f"Aviso: Linha {linha_num} em '{nome_arquivo}' ignorada - Data inválida ('{data_str}').")
                    continue
                if pd.isna(valor_final) or valor_final == 0:
                    continue
                
                linha_processada = ({
                    'Data': data,
                    'Descrição': str(descricao_str),
                    'Valor': valor_final
                })
                if col_categoria and col_categoria in row and pd.notna(row[col_categoria]):
                    linha_processada['Categoria'] = str(row[col_categoria])
                
                linhas_validas.append(linha_processada)
            except Exception as e:
                avisos.append(f"Aviso: Linha {linha_num} em '{nome_arquivo}' ignorada por erro: {e}")
                continue

        if not linhas_validas:
            avisos.insert(0, f"Nenhuma transação válida encontrada em '{nome_arquivo}'.")
            return None, avisos

        df_limpo = pd.DataFrame(linhas_validas)
        avisos.insert(0, f"Arquivo '{nome_arquivo}': {len(df_limpo)} de {total_linhas_inicial} transações importadas com sucesso.")
        print("--- [PARSER] Colunas do DataFrame após o parse:", df_limpo.columns.tolist())
        return df_limpo, avisos

    except Exception as e:
        print(f"--- ERRO NO PARSER: {e} ---")
        return None, [f"Erro ao processar o arquivo: {e}"]
    
    