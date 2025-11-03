import os
import google.generativeai as genai
import json
from datetime import datetime # Importa o datetime para a nova função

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

# --- [FUNÇÃO ATUALIZADA V4.0] ---
# Esta é a ÚNICA função que foi alterada.
# Ela agora entende o JSON completo com Metas e Projeções.
# ---
def gerar_sumario_ia(analise_json: dict) -> str | None:
    """
    Recebe o JSON completo da análise (KPIs, Metas, Projeção) e gera um
    Sumário Executivo e um Plano de Ação em formato de texto.
    """
    try:
        genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
    except KeyError:
        print("ERRO CRÍTICO: Chave da API do Google não configurada.")
        return "Serviço de IA não configurado. Verifique a chave da API."

    try:
        # --- 1. Pré-processamento de Dados ---
        # Vamos formatar os dados para que a IA os entenda facilmente.
        
        kpis = analise_json.get("kpis", {})
        
        # Formata os KPIs e Metas (OKRs)
        kpi_str_list = []
        for key, data in kpis.items():
            current = data.get('current', 0)
            target = data.get('target') # Pode ser None
            
            # Formatação especial para %
            unit = "R$" if key not in ['percentMargemContribuicao', 'numVendas'] else ""
            suffix = "%" if key == 'percentMargemContribuicao' else ""
            
            # Formata o valor atual
            current_str = f"{unit}{current:,.2f}{suffix}" if unit == "R$" else f"{current}{suffix}"
            if key == 'numVendas': current_str = str(current)
                
            kpi_line = f"- {key.title()}: {current_str}"
            
            # Adiciona a Meta (Target) se ela existir
            if target is not None:
                target_str = f"{unit}{target:,.2f}{suffix}" if unit == "R$" else f"{target}{suffix}"
                if key == 'numVendas': target_str = str(target)
                
                # Calcula o progresso
                progress_str = ""
                if target != 0:
                    progress_percent = (current / target) * 100
                    progress_str = f" ({progress_percent:.0f}% da meta)"
                kpi_line += f" (Meta: {target_str}{progress_str})"
                
            kpi_str_list.append(kpi_line)
        
        kpi_context = "\n".join(kpi_str_list)

        # Processa a Projeção de Caixa
        projecao_data = analise_json.get("fluxoCaixaDiario", [])
        projecao_str = "Não foi possível calcular a projeção."
        if projecao_data:
            # Encontra o último saldo real
            saldo_final_real = projecao_data[0]['saldo'] # Default
            for i in range(len(projecao_data) - 1, -1, -1):
                if 'saldo' in projecao_data[i] and projecao_data[i]['saldo'] is not None:
                    saldo_final_real = projecao_data[i]['saldo']
                    break
            
            saldo_final_proj = projecao_data[-1].get('saldo_projetado', saldo_final_real)
            
            dia_negativo = "Nenhum"
            for dia in projecao_data:
                if dia.get('saldo_projetado', 0) < 0:
                    dia_negativo = dia['data']
                    break
            
            projecao_str = f"""
            - Saldo Atual: R$ {saldo_final_real:,.2f}
            - Saldo Projetado (30 dias): R$ {saldo_final_proj:,.2f}
            - Previsão de Caixa Negativo: {dia_negativo}
            """
            
        # Processa os Rankings
        ranking_despesas = analise_json.get("rankingDespesas", [])
        ranking_custos_fixos = analise_json.get("rankingCustosFixos", [])
        top_clientes = analise_json.get("topClientes", [])

        # --- 2. Criação do Contexto para a IA ---
        contexto_str = f"""
        DADOS FINANCEIROS ESTRATÉGICOS DO CLIENTE:

        1. KPIs Principais e Metas (OKRs):
        {kpi_context}

        2. Projeção de Fluxo de Caixa ("Bola de Cristal"):
        {projecao_str}

        3. Rankings de Custo e Receita:
        - Maiores Despesas (Todas): {ranking_despesas}
        - Maiores Custos Fixos (por Categoria): {ranking_custos_fixos}
        - Maiores Clientes/Fontes de Receita: {top_clientes}
        
        4. Transações Não Categorizadas:
        - Quantidade: {len(analise_json.get("transacoesNaoCategorizadas", []))}
        """

        # --- 3. O Novo Prompt "Consultor 4.0" ---
        prompt = f"""
        Você é um Consultor Financeiro Sênior da LeadPym. Seu apelido é "O Estrategista".
        Sua especialidade é transformar dados brutos em um plano de ação claro e direto para donos de PMEs.
        Analise os dados estratégicos abaixo, que incluem KPIs, Metas (OKRs) e Projeções de Caixa.

        Seu relatório deve ter 3 seções em formato Markdown:

        ### 1. Sumário Executivo
        (Seja direto. O cliente bateu o martelo? Onde está o maior risco?
        Ex: "Este mês, o resultado foi negativo, R$ 1.200 abaixo da meta de Lucro. O risco principal é sua Margem de Contribuição de -16.8%, que está tornando o Ponto de Equilíbrio impossível de atingir.")

        ### 2. Análise de Metas (OKR)
        (Compare o "Realizado" vs. "Meta" para os KPIs. Elogie as vitórias e aponte as falhas.)
        * **Receita:** (Ex: "Atingiu 88% da meta, faltando R$ 2.094.")
        * **Custos:** (Ex: "Parabéns, seus Custos Fixos ficaram R$ 150 *abaixo* da meta.")
        * **Lucro:** (Ex: "O Lucro ficou 110% *abaixo* da meta, indicando que o foco deve ser em custos.")

        ### 3. Projeção e Plano de Ação
        (Esta é a parte mais importante. Use a "Bola de Cristal".)
        * **A Projeção:** (Ex: "**ATENÇÃO:** Nossa projeção indica que seu caixa ficará negativo no dia 22/11 se nada for feito.")
        * **Plano de Ação Imediato:** (Dê 2 ou 3 ações claras baseadas nos dados.)
        * (Ex: "1. **Corrigir a Margem:** Sua Margem de Contribuição de -16.8% é o problema central. Você está pagando para vender.
        * (Ex: "2. **Atacar Custos:** O 'Ranking de Despesas' mostra que 'Impostos' e 'Custo Operacional' são seus maiores vilões. Renegocie ou otimize essas categorias.")
        * (Ex: "3. **Configuração:** Vimos que {len(analise_json.get("transacoesNaoCategorizadas", []))} transações não foram categorizadas. Vá à plataforma e ensine a IA para termos 100% de precisão.")

        ---
        Contexto dos Dados:
        {contexto_str}
        ---

        Por favor, gere o relatório.
        """

        model = genai.GenerativeModel('gemini-flash-latest')
        safety_settings = [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
        ]
        response = model.generate_content(prompt, safety_settings=safety_settings)
        
        return response.text 

    except Exception as e:
        print(f"--- ERRO ao chamar a API do Gemini para gerar sumário: {e} ---")
        return f"Ocorreu um erro ao gerar a análise da IA: {e}"

