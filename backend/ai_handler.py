import os
import google.generativeai as genai
import json

def get_column_mapping_from_ai(amostra_csv: str) -> dict:
    """
    Recebe as primeiras linhas de um CSV, envia para a IA do Gemini e retorna
    um dicionário com o mapeamento das colunas para o nosso formato padrão.
    """
    try:
        genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
    except KeyError:
        # Se a chave não for encontrada, retorna um erro claro.
        print("ERRO CRÍTICO: Chave da API do Google não configurada.")
        return {"erro": "Chave da API não configurada no servidor."}

    prompt = f"""
    Você é um assistente de análise de dados financeiros, especialista em extratos bancários do Brasil.
    Sua tarefa é analisar as primeiras linhas de um extrato (em formato texto/csv) e retornar um objeto JSON com um único objetivo: mapear os nomes das colunas do extrato para um formato padrão que meu sistema entende.

    O formato padrão que eu preciso é:
    - "data": A coluna que contém a data da transação.
    - "descricao": A coluna que melhor descreve o lançamento (geralmente 'Título', 'Descrição', 'Histórico', etc.).
    - "valor": A coluna que contém o valor numérico da transação.

    Se o extrato tiver colunas separadas para "Débito" e "Crédito", mapeie ambas para "valor" e adicione uma chave "tipo_valor" com o valor "separado".
    Exemplo para Crédito/Débito: {{"data": "Data", "descricao": "Lançamento", "valor": ["Débito", "Crédito"], "tipo_valor": "separado"}}

    Analise o extrato de exemplo abaixo:
    ---
    {amostra_csv}
    ---

    Com base na sua análise, retorne APENAS o objeto JSON com o mapeamento. Não inclua nenhuma outra palavra, explicação ou os caracteres ```json ... ``` na sua resposta.
    """

    try:
        model = genai.GenerativeModel('gemini-flash-latest')
        response = model.generate_content(prompt)
        
        # Limpa a resposta para garantir que é um JSON válido
        resposta_limpa = response.text.strip()
        
        # Converte a string JSON em um dicionário Python
        mapeamento = json.loads(resposta_limpa)
        return mapeamento

    except Exception as e:
        print(f"ERRO ao chamar a API do Gemini: {e}")
        return {"erro": f"Falha ao comunicar com a IA: {e}"}
    
def get_entity_from_ai(descricao: str) -> str | None:
    """
    Recebe uma descrição de transação e usa a IA do Gemini para extrair
    o nome da pessoa ou empresa, focando em casos complexos onde RegEx falha.
    Retorna o nome extraído ou None se não conseguir.
    """
    try:
        genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
    except KeyError:
        print("ERRO CRÍTICO: Chave da API do Google não configurada.")
        return None # Retorna None em caso de erro de chave

    prompt = f"""
    Você é um especialista em interpretar descrições de extratos bancários do Brasil.
    Sua tarefa é extrair APENAS o nome da PESSOA ou EMPRESA principal mencionada na descrição abaixo.
    Ignore termos como 'PIX', 'TED', 'PAGTO', 'RECEBIDO', 'ENVIADO', 'CPF', 'CNPJ', 'COMPRA APROVADA', 'CARTAO FINAL'.
    Se a descrição contiver "CLIENTE:", foque no nome após isso.
    Retorne APENAS o nome extraído, com a capitalização correta (Ex: Joao da Silva, Lojas Americanas S.A.).
    Se não conseguir identificar um nome claro, retorne a palavra "Desconhecido".

    Descrição para analisar:
    ---
    {descricao}
    ---

    Nome extraído:
    """

    try:
        model = genai.GenerativeModel('gemini-flash-latest') # Ou o modelo que preferir
        response = model.generate_content(prompt)
        
        resposta_limpa = response.text.strip()
        
        # Validação simples para evitar respostas muito longas ou vazias da IA
        if resposta_limpa and len(resposta_limpa) < 50: # Limita o tamanho para evitar lixo
            return resposta_limpa
        else:
            return "Desconhecido" # Retorna "Desconhecido" se a resposta for estranha

    except Exception as e:
        print(f"--- ERRO ao chamar a API do Gemini para extrair entidade: {e} ---")
        return None # Retorna None em caso de erro na API

def sugerir_categoria_ia(descricao: str, categorias_validas: list) -> str | None:
    """
    Recebe uma descrição de transação e uma lista de categorias válidas.
    Usa a IA do Gemini para sugerir a categoria mais provável da lista.
    Retorna o nome da categoria sugerida ou None se não conseguir.
    """
    try:
        genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
    except KeyError:
        print("ERRO CRÍTICO: Chave da API do Google não configurada.")
        return None

    # Converte a lista de categorias em uma string para o prompt
    lista_categorias_str = ", ".join(f"'{cat}'" for cat in categorias_validas)

    prompt = f"""
    Você é um assistente de contabilidade sênior. Sua tarefa é analisar a descrição de uma transação bancária e sugerir a categoria correta, baseando-se ESTRITAMENTE na lista de categorias válidas fornecida.

    Lista de Categorias Válidas:
    [{lista_categorias_str}]

    Descrição para analisar:
    "{descricao}"

    Analise a descrição e retorne APENAS UMA palavra da lista de categorias válidas.
    Se a descrição for uma venda (ex: "Venda de Açaí"), sugira 'Vendas'.
    Se for um fornecedor de produto (ex: "Laticínios"), sugira 'Fornecedores'.
    Se for um software (ex: "Spotify"), sugira 'Assinaturas'.
    Se for um imposto (ex: "DASN"), sugira 'Impostos'.
    
    Se nenhuma categoria da lista parecer correta, retorne a palavra "None".

    Categoria Sugerida:
    """

    try:
        model = genai.GenerativeModel('gemini-flash-latest')
        response = model.generate_content(prompt)
        
        resposta_limpa = response.text.strip().title() # .title() para capitalizar (ex: "fornecedores" -> "Fornecedores")
        
        # Validação: A resposta da IA está na nossa lista ou é "None"?
        if resposta_limpa in categorias_validas:
            return resposta_limpa
        else:
            # Se a IA retornar "None" ou qualquer outra coisa, nós tratamos como nulo
            if resposta_limpa != "None":
                print(f"--- [IA Categoria] IA sugeriu '{resposta_limpa}', que não é válida ou é 'None'. Retornando None. ---")
            return None 

    except Exception as e:
        print(f"--- ERRO ao chamar a API do Gemini para sugerir categoria: {e} ---")
        return None

def gerar_sumario_ia(analise_json: dict) -> str | None:
    """
    Recebe o JSON completo da análise de fluxo de caixa e gera um
    Sumário Executivo e um Plano de Ação em formato de texto.
    """
    try:
        genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
    except KeyError:
        print("ERRO CRÍTICO: Chave da API do Google não configurada.")
        return None

    # Formatamos os dados para que a IA os entenda facilmente
    # (Não precisamos enviar o JSON inteiro, apenas as partes importantes)
    kpis = analise_json.get("kpis", {})
    ranking_despesas = analise_json.get("rankingDespesas", [])
    top_clientes = analise_json.get("topClientes", [])
    nao_categorizadas = analise_json.get("transacoesNaoCategorizadas", [])

    # Criamos um "contexto" em texto simples para a IA
    contexto_str = f"""
    DADOS FINANCEIROS DO CLIENTE:

    1. KPIs Principais (vs. período anterior):
       - Receita Total: R$ {kpis.get('receitaTotal', {}).get('current', 0):.2f} (Variação: {kpis.get('receitaTotal', {}).get('change', 0) * 100:.0f}%)
       - Despesa Total: R$ {kpis.get('despesaTotal', {}).get('current', 0):.2f} (Variação: {kpis.get('despesaTotal', {}).get('change', 0) * 100:.0f}%)
       - Lucro Líquido: R$ {kpis.get('lucroLiquido', {}).get('current', 0):.2f} (Variação: {kpis.get('lucroLiquido', {}).get('change', 0) * 100:.0f}%)

    2. Ranking de Maiores Despesas (Categoria):
        {ranking_despesas}

    3. Top 5 Clientes (Entidade):
        {top_clientes}

    4. Transações Não Categorizadas:
        - Quantidade: {len(nao_categorizadas)}
    """

    prompt = f"""
    Você é um Consultor Financeiro Sênior da LeadPym, especializado em "Consultoria de Risco" para PMEs.
    Eu sou o consultor júnior. Analise os dados brutos abaixo e escreva um "Sumário Executivo" e um "Plano de Ação" para eu apresentar ao meu cliente.

    Seja direto, profissional e foque em insights acionáveis. Destaque os riscos (ex: despesa crescendo mais que receita, lucro caindo) e as oportunidades (ex: receita subindo).
    Use markdown simples para formatar a resposta (ex: **Título** e *tópicos*).

    Contexto dos Dados:
    {contexto_str}

    Por favor, gere o relatório.
    """

    try:
        model = genai.GenerativeModel('gemini-flash-latest')
        # Configuração para evitar bloqueios de segurança desnecessários
        safety_settings = [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
        ]
        response = model.generate_content(prompt, safety_settings=safety_settings)
        
        return response.text # Retorna o texto completo gerado pela IA

    except Exception as e:
        # Se der erro (ex: 429 Quota), retorna uma mensagem de erro amigável
        print(f"--- ERRO ao chamar a API do Gemini para gerar sumário: {e} ---")
        return "Ocorreu um erro ao gerar a análise da IA. Verifique os limites da sua API ou a configuração de segurança."