# Em: backend/parsers.py (VERSÃO FINAL COM IA OTIMIZADA)

import pandas as pd
import numpy as np
import re
import os

try:
    from ai_handler import get_entity_from_ai 
except ImportError:
    print("AVISO: ai_handler.py ou get_entity_from_ai não encontrado. O fallback da IA não funcionará.")
    get_entity_from_ai = None 

def extrair_entidade_hibrida(row):
    descricao = str(row.get('Descrição', '')).strip()
    if not descricao:
        return "Desconhecido"
    
    descricao_upper = descricao.upper()

    # --- TENTATIVA 1: LÓGICA REGEX (RÁPIDA E BARATA) ---
    
    # --- [MUDANÇA 1: REGRA MAIS POTENTE] ---
    # Adicionamos uma regra para "Cliente - Nome"
    match_pix = re.search(r'PIX.*?(?:-|P/|PARA|DE|CLIENTE|RECEBIDO|ENVIADO)[:\s]+([A-Z\sÇÃÕÉÍÁÚÂÊÔ&0-9\.\*]+)', descricao_upper)
    if match_pix:
        entidade = match_pix.group(1).strip()
        # Limpa sujeira comum no final (ex: "- CPF...")
        entidade = re.split(r'\s-\s(CPF|CNPJ|BCO|AG)', entidade)[0]
        if len(entidade) > 2: return entidade.title()

    # 2. CLIENTE (A sua regra nova, mantida)
    match_cliente = re.search(r'CLIENTE\s*[-:]\s*([A-Z\sÇÃÕÉÍÁÚÂÊÔ&]+)', descricao_upper)
    if match_cliente: return match_cliente.group(1).strip().title()

    # 3. PAGTO (Agora pega "PAGTO" + qualquer coisa)
    match_pagto = re.search(r'PAGTO\s+(?:EFETUADO\s+)?[-:]?\s*([A-Z\sÇÃÕÉÍÁÚÂÊÔ&0-9\.\*]+)', descricao_upper)
    if match_pagto:
        entidade = match_pagto.group(1).strip()
        # Remove palavras chatas que o RegEx pegou junto (ex: "BOLETO")
        entidade = re.sub(r'^(BOLETO|CONTA|COBRANCA|TITULO)\s+[-:]?\s*', '', entidade)
        if len(entidade) > 2: return entidade.title()

    # 4. CARTÃO (Compra)
    match_card = re.search(r'(?:COMPRA|PGTO|PAGAMENTO)?\s*(?:CARTAO|DEBITO|CREDITO).*?\s+([\w\s\.\*]+?)(?:\s+\d{2}/\d{2}|\s*$)', descricao_upper)
    if match_card: return match_card.group(1).strip().title()

    # 5. TED/DOC/TEF
    match_ted = re.search(r'(?:TED|DOC|TEF)\s+.*?\s+[-:]\s+([A-Z\sÇÃÕÉÍÁÚÂÊÔ&]+)', descricao_upper)
    if match_ted: return match_ted.group(1).strip().title()

    palavras_chave_conhecidas = ['IFOOD', 'UBER', 'GOOGLE', 'FACEBOOK', 'SPOTIFY', 'NETFLIX', 'HUBSPOT', 'CANVA']
    for chave in palavras_chave_conhecidas:
        if chave in descricao_upper:
            return chave.title()

    # --- TENTATIVA 2: O "PORTEIRO INTELIGENTE" (SMART GATE) ---
    
    # Palavras que indicam uma descrição "complexa" que PRECISA de IA
    # --- [MUDANÇA 2: PORTEIRO MAIS RÍGIDO] ---
    # Removemos 'CLIENTE' da lista de gatilhos
    PALAVRAS_GATILHO_IA = ['PIX', 'TED', 'TEF', 'PAGTO', 'COBRANCA', 'CPF', 'CNPJ', 'RECEBIDO DE', 'ENVIADO PARA']
    # --- [FIM DA MUDANÇA 2] ---
    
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
            # Captura o erro 429 (quota) e apenas loga, sem parar a execução
            print(f"--- [IA Híbrida] ERRO ao chamar IA: {e}. Usando fallback simples. ---")
    
    # --- FALLBACK FINAL (SE REGEX E IA FALHAREM, OU SE A DESCRIÇÃO FOR "SIMPLES") ---
    fallback_final = descricao.title()
    
    # Limpa o fallback de lixo comum
    fallback_final = fallback_final.replace("Pix Recebido - ", "").replace("Pix Enviado - ", "").replace("Pagto Cobranca - ", "")
    # A linha "Cliente - Mark Leite" vai cair aqui se o RegEx novo falhar,
    # mas o RegEx novo NÃO VAI falhar.
    fallback_final = fallback_final[:60].strip() 

    return fallback_final if len(fallback_final) > 2 else "Desconhecido"


def extrair_entidade_v4(row):
    # (Sua função extrair_entidade_v4 continua aqui, sem alterações)
    if 'Descrição' not in row or pd.isna(row['Descrição']):
        return "Descrição Ausente"
    descricao = str(row['Descrição']).upper()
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


def _converter_valor_inteligente(valor_str):
    # (Sua função _converter_valor_inteligente continua aqui, sem alterações)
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


def _detectar_mapeamento_automatico(caminho_arquivo):
    # (Sua função _detectar_mapeamento_automatico continua aqui, sem alterações)
    try:
        df_header = pd.read_excel(caminho_arquivo, nrows=0) if str(caminho_arquivo).lower().endswith('.xlsx') else pd.read_csv(caminho_arquivo, nrows=0, sep=None, engine='python', encoding='latin1')
        colunas_do_arquivo = df_header.columns.tolist()
    except Exception as e:
        print(f"Erro ao ler cabeçalho: {e}")
        return None, [f"Erro ao ler cabeçalho do arquivo: {e}"]

    mapeamento = {'tipo_valor': 'unico'}
    colunas_encontradas = {} 

    def normalizar(s):
        s = str(s).lower().strip()
        s = s.replace('r$', 'rs')
        s = re.sub(r'[áàâã]', 'a', s)
        s = re.sub(r'[éèê]', 'e', s)
        s = re.sub(r'[íìî]', 'i', s)
        s = re.sub(r'[óòôõ]', 'o', s)
        s = re.sub(r'[úùû]', 'u', s)
        s = re.sub(r'ç', 'c', s)
        s = re.sub(r'[^a-z0-9]', '', s) 
        return s

    colunas_norm = {normalizar(col): col for col in colunas_do_arquivo}

    for possivel_nome in ['data', 'date', 'dia', 'lancamento', 'lançamento']:
        if possivel_nome in colunas_norm:
            mapeamento['data'] = colunas_norm[possivel_nome]
            colunas_encontradas[mapeamento['data']] = True
            break
    
    for possivel_nome in ['descricao', 'descrica', 'descriçao', 'detalhes', 'historico']:
        if possivel_nome in colunas_norm and colunas_norm[possivel_nome] not in colunas_encontradas:
            mapeamento['descricao'] = colunas_norm[possivel_nome]
            colunas_encontradas[mapeamento['descricao']] = True
            break
            
    if 'descricao' not in mapeamento and 'lancamento' in colunas_norm and colunas_norm['lancamento'] not in colunas_encontradas:
        mapeamento['descricao'] = colunas_norm['lancamento']
        colunas_encontradas[mapeamento['descricao']] = True

    for possivel_nome in ['categoria', 'classificacao', 'classificaçao']:
        if possivel_nome in colunas_norm and colunas_norm[possivel_nome] not in colunas_encontradas:
            mapeamento['categoria'] = colunas_norm[possivel_nome]
            colunas_encontradas[mapeamento['categoria']] = True
            break

    col_debito = None
    col_credito = None
    
    for possivel_nome in ['debito', 'debit', 'saida', 'despesa']:
        if possivel_nome in colunas_norm and colunas_norm[possivel_nome] not in colunas_encontradas:
            col_debito = colunas_norm[possivel_nome]
            break
            
    for possivel_nome in ['credito', 'credit', 'entrada', 'receita']:
        if possivel_nome in colunas_norm and colunas_norm[possivel_nome] not in colunas_encontradas:
            col_credito = colunas_norm[possivel_nome]
            break

    if col_debito and col_credito:
        mapeamento['tipo_valor'] = 'separado'
        mapeamento['valor'] = (col_debito, col_credito)
        colunas_encontradas[col_debito] = True
        colunas_encontradas[col_credito] = True
    else:
        for possivel_nome in ['valor', 'valorrs', 'total', 'montante']:
            if possivel_nome in colunas_norm and colunas_norm[possivel_nome] not in colunas_encontradas:
                mapeamento['tipo_valor'] = 'unico'
                mapeamento['valor'] = colunas_norm[possivel_nome]
                colunas_encontradas[mapeamento['valor']] = True
                break
    
    if mapeamento.get('tipo_valor') == 'unico':
        for possivel_nome in ['tipo', 'tipolancamento', 'delancam']:
            if possivel_nome in colunas_norm and colunas_norm[possivel_nome] not in colunas_encontradas:
                if possivel_nome != normalizar(mapeamento.get('categoria', '')): 
                    mapeamento['tipo_movimentacao'] = colunas_norm[possivel_nome]
                    colunas_encontradas[mapeamento['tipo_movimentacao']] = True
                    break

    if 'data' not in mapeamento or 'descricao' not in mapeamento or 'valor' not in mapeamento:
        avisos = [f"Erro Crítico: O detetive não conseguiu mapear as colunas essenciais. 'data' (encontrado: {'data' in mapeamento}), 'descricao' (encontrado: {'descricao' in mapeamento}), 'valor' (encontrado: {'valor' in mapeamento})."]
        print(f"--- [DETETIVE] Falha no mapeamento. Colunas encontradas: {colunas_do_arquivo}")
        print(f"--- [DETETIVE] Colunas normalizadas: {list(colunas_norm.keys())}")
        return None, avisos

    print(f"--- [DETETIVE] Mapeamento gerado: {mapeamento} ---")
    return mapeamento, []


def parse_universal_extrato(caminho_arquivo, mapeamento_colunas):
    # (Sua função parse_universal_extrato continua aqui, sem alterações)
    avisos = []
    nome_arquivo = os.path.basename(caminho_arquivo)
    try:
        df = pd.read_excel(caminho_arquivo, dtype=str) if str(caminho_arquivo).lower().endswith('.xlsx') else pd.read_csv(caminho_arquivo, dtype=str, sep=None, engine='python', encoding='latin1')
        total_linhas_inicial = len(df)
        
        col_data = mapeamento_colunas.get('data')
        col_descricao = mapeamento_colunas.get('descricao')
        col_categoria = mapeamento_colunas.get('categoria')
        col_tipo_mov = mapeamento_colunas.get('tipo_movimentacao') 

        if not all([col_data, col_descricao]):
            return None, [f"Erro Crítico: O mapeamento automático falhou em encontrar 'data' ou 'descricao'."]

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
                    valor_bruto = _converter_valor_inteligente(row.get(mapeamento_colunas['valor']))
                    
                    if pd.isna(valor_bruto):
                        valor_final = np.nan
                    else:
                        valor_final = valor_bruto
                        
                        if col_tipo_mov and pd.notna(row.get(col_tipo_mov)):
                            tipo_str = str(row[col_tipo_mov]).lower()
                            
                            if any(s in tipo_str for s in ['despesa', 'saida', 'saída', 'debito', 'débito', 'pagamento', 'pix enviado']):
                                valor_final = -abs(valor_bruto)
                            
                            elif any(s in tipo_str for s in ['receita', 'entrada', 'credito', 'crédito', 'recebimento', 'pix recebido']):
                                valor_final = abs(valor_bruto)
                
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