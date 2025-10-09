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