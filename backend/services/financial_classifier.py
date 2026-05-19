import os
import json
import re
import unicodedata

class FinancialClassifier:
    def __init__(self, json_path=None):
        # Define o caminho padrão caso não seja passado
        if json_path is None:
            # Caminho relativo seguro apontando para config/financial_keywords.json
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.json_path = os.path.join(base_dir, 'config', 'financial_keywords.json')
        else:
            self.json_path = json_path
            
        self.keywords_bundle = self._load_keywords()

    def _load_keywords(self):
        """Carrega o arquivo JSON com as regras e palavras-chave."""
        try:
            with open(self.json_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"[CLASSIFIER] Erro crítico ao carregar financial_keywords.json: {e}")
            return {"ENTRADAS": {}, "SAIDAS": {}}

    def _normalize_text(self, text):
        """Remove acentos, caracteres especiais e força letras maiúsculas para evitar falsos negativos."""
        if not text or not isinstance(text, str):
            return ""
        # Remove acentuação
        text = "".join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')
        # Mantém apenas letras, números e espaços, limpando o resto e forçando UPPERCASE
        text = re.sub(r'[^A-Z0-9\s]', '', text.upper())
        return text.strip()

    def classify_transaction(self, descricao, valor):
        """
        Classifica uma única transação com base no valor (sinal) e descrição.
        Retorna um dicionário completo com metadados e nível de confiança.
        """
        # Inicializa o contrato padrão de retorno (Fallback/Não Encontrado)
        result = {
            "categoria": "Sem Categoria",
            "nivel_confianca": "NENHUMA",
            "palavra_chave_responsavel": None,
            "regra_utilizada": "Nenhuma correspondência encontrada"
        }

        if not descricao:
            return result

        # 1. Identifica o fluxo pelo sinal do valor
        is_entrada = valor > 0
        grupo_fluxo = "ENTRADAS" if is_entrada else "SAIDAS"
        regras_fluxo = self.keywords_bundle.get(grupo_fluxo, {})

        # Normaliza a descrição para a busca
        descricao_limpa = self._normalize_text(descricao)

        # 2. Varredura inteligente nas palavras-chave do fluxo correspondente
        for categoria, palavras_chave in regras_fluxo.items():
            for kw in palavras_chave:
                kw_limpa = self._normalize_text(kw)
                
                # Se a palavra-chave estiver contida na descrição da transação
                if kw_limpa and (kw_limpa in descricao_limpa):
                    # Encontrou um match perfeito de alta confiança!
                    return {
                        "categoria": categoria,
                        "nivel_confianca": "ALTA",
                        "palavra_chave_responsavel": kw,
                        "regra_utilizada": f"Match de Palavra-chave no grupo {grupo_fluxo}"
                    }

        # Caso não encontre match, retorna o esqueleto pronto para acionar a IA ou validação humana no Front
        return result