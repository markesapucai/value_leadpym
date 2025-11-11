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
    Recebe o JSON completo da análise (KPIs, Metas, Projeção, Breakdown) e gera um
    Sumário Executivo e um Plano de Ação 5W2H em formato de texto.
    """
    try:
        genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
    except KeyError:
        print("ERRO CRÍTICO: Chave da API do Google não configurada.")
        return "Serviço de IA não configurado. Verifique a chave da API."
        
    # Esta verificação é redundante se a de cima for mantida, mas por segurança:
    if not genai: 
        return "Serviço de IA não configurado (genai não importado)."

    try:
        # --- 1. Pré-processamento de Dados (Mais completo) ---
        kpis = analise_json.get("kpis", {})
        
        # Formata os KPIs e Metas (OKRs)
        kpi_str_list = []
        kpis_para_relatorio = [
            'receitaTotal', 'despesaOperacional', 'lucroOperacional', 
            'custosPessoais', 'lucroLiquido', 'pontoDeEquilibrio', 
            'percentMargemContribuicao', 'percentMargemLiquida', 'ticketMedio'
        ]
        
        for key in kpis_para_relatorio:
            if key not in kpis:
                continue
                
            data = kpis[key]
            current = data.get('current', 0)
            target = data.get('target') # Pode ser None
            
            unit = "R$" if key not in ['percentMargemContribuicao', 'percentMargemLiquida', 'numVendas'] else ""
            suffix = "%" if key in ['percentMargemContribuicao', 'percentMargemLiquida'] else ""
            
            # Formata o valor atual
            current_str = f"{unit}{current:,.2f}{suffix}" if unit == "R$" else f"{current:.1f}{suffix}"
            if key == 'numVendas': current_str = str(current)
                
            kpi_line = f"- {key.title()}: {current_str}"
            
            # Adiciona a Meta (Target) se ela existir
            if target is not None:
                target_str = f"{unit}{target:,.2f}{suffix}" if unit == "R$" else f"{target:.1f}{suffix}"
                if key == 'numVendas': target_str = str(target)
                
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
        if projecao_data and len(projecao_data) > 30: # Garante que temos dados de projeção
            saldo_final_real = projecao_data[-31]['saldo']
            saldo_final_proj = projecao_data[-1]['saldo_projetado']
            
            dia_negativo = "Nenhum (Projeção positiva)"
            for dia in projecao_data:
                if dia.get('saldo_projetado', 0) < 0:
                    dia_negativo = f"Em {dia['data']}"
                    break
            
            projecao_str = f"""
            - Saldo Atual: R$ {saldo_final_real:,.2f}
            - Saldo Projetado (30 dias): R$ {saldo_final_proj:,.2f}
            - Previsão de Caixa Negativo: {dia_negativo}
            """
            
        # Processa os Rankings (Convertendo de lista de listas para JSON)
        def list_to_dict_str(lista):
            if not lista: return "Nenhum"
            # Converte para o formato {"nome": "Item 1", "valor": "R$ 123,45"}
            return json.dumps([{"nome": item[0], "valor": f"R$ {item[1]:,.2f}"} for item in lista])

        ranking_despesas_str = list_to_dict_str(analise_json.get("rankingDespesas", []))
        ranking_custos_fixos_str = list_to_dict_str(analise_json.get("rankingCustosFixos", []))
        top_clientes_str = list_to_dict_str(analise_json.get("topClientes", []))

        # --- [NOVO V5.3] Adiciona o Breakdown ao Contexto ---
        # Converte o breakdown (que já é um dict de listas) para JSON
        breakdown_categorias_dict = analise_json.get("breakdownCategorias", {})
        breakdown_categorias_str = json.dumps({
            categoria: [{"nome": item[0], "valor": f"R$ {item[1]:,.2f}"} for item in lista]
            for categoria, lista in breakdown_categorias_dict.items()
        })
        # --- [FIM DA MUDANÇA] ---


        # --- 2. Criação do Contexto para a IA (Mais Robusto) ---
        contexto_str = f"""
        DADOS FINANCEIROS ESTRATÉGICOS DO CLIENTE:

        1. KPIs Principais e Metas (OKRs):
        {kpi_context}

        2. Projeção de Fluxo de Caixa ("Bola de Cristal"):
        {projecao_str}

        3. Rankings de Custo e Receita (em formato JSON):
        - Maiores Despesas (por Categoria): {ranking_despesas_str}
        - Maiores Custos Fixos (por Categoria): {ranking_custos_fixos_str}
        - Maiores Clientes/Fontes de Receita: {top_clientes_str}
        
        4. Detalhamento (Drill-Down) das Principais Categorias (JSON):
        - (Mostra o Top 3 de *entidades* dentro de cada *categoria* de despesa)
        - {breakdown_categorias_str}
        
        5. Transações Não Categorizadas:
        - Quantidade: {len(analise_json.get("transacoesNaoCategorizadas", []))}
        """

        # --- 3. O Novo Prompt "Consultor Nível 7" (Inspirado no 5W2H) ---
        prompt = f"""
        Você é um Consultor Financeiro Sênior da LeadPym. Seu apelido é "O Estrategista".
        Sua especialidade é transformar dados brutos em um plano de ação claro, palpável e específico para donos de PMEs.
        Analise os dados estratégicos abaixo, que incluem KPIs, Metas (OKRs), Projeções de Caixa e o Detalhamento (Drill-Down) das categorias.

        Seu relatório deve ter 3 seções em formato Markdown:

        ### 1. Sumário Executivo
        (Seja direto. Onde está o maior risco? Qual a maior oportunidade?
        Ex: "Este mês, seu negócio (Lucro Operacional) foi lucrativo, gerando R$ 3.755. No entanto, suas retiradas pessoais de R$ 14.782 drenaram o caixa, resultando em um prejuízo líquido de R$ 11.027.")

        ### 2. Análise de Metas (OKR)
        (Compare o "Realizado" vs. "Meta" para os KPIs. Seja específico.)
        * **Receita:** (Ex: "Você atingiu R$ 15.905, ficando 11% abaixo da sua meta de R$ 18.000.")
        * **Custos:** (Ex: "Parabéns, seus Custos Fixos ficaram R$ 150 *abaixo* da meta.")

        ### 3. Plano de Ação Palpável (Método 2W1H)
        (Esta é a parte mais importante. Use a estrutura 'O Quê?', 'Por Quê?', 'Como?', inspirado no PDF da UFLA Jr.)
        
        **Instrução Crítica:** Para o 'Como?', use o `Detalhamento (Drill-Down) das Principais Categorias` para ser específico. 
        NÃO diga "Reduza o Custo Operacional". 
        DIGA "Foque em renegociar com a **MaxFoods Supply S.A.**, que representa 30% do seu Custo Operacional."
        
        **Objetivo 1: Estancar a "Sangria" da Margem de Contribuição**
        * **O Quê? (What?):** Atacar a categoria de despesa X (o maior vilão do 'Ranking de Despesas').
        * **Por Quê? (Why?):** Porque ela é a principal causa da sua 'percentMargemContribuicao' ser negativa (Ex: -16.8%).
        * **Como? (How?):** (Use o 'Detalhamento (Drill-Down)' para citar as *entidades* específicas.)
          (Ex: "1. Renegociar imediatamente com a **'MaxFoods Supply S.A.'** (R$ 4.500). 2. Buscar orçamentos alternativos para o **'Aluguel Comercial'** (R$ 5.000).")

        **Objetivo 2: Controlar a Mistura Pessoal x Empresarial**
        * **O Quê? (What?):** Definir um teto de retirada pessoal (Pró-labore).
        * **Por Quê? (Why?):** (Use os dados do KPI.) Porque seu negócio (Lucro Operacional) gerou R$ X, mas suas retiradas pessoais (Custos Pessoais) foram R$ Y, causando o prejuízo final.
        * **Como? (How?):** "Definir uma meta de retirada pessoal (na ConfigPage) *abaixo* do seu Lucro Operacional. Tente R$ Z para este mês."
        
        **Objetivo 3: Ação Imediata de Curto Prazo**
        * **O Quê? (What?):** Reverter a Projeção de Caixa Negativa.
        * **Por Quê? (Why?):** (Use a Projeção.) Porque nossa "Bola de Cristal" indica que seu caixa ficará negativo no dia X.
        * **Como? (How?):** "Implementando as ações 1 e 2 acima."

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