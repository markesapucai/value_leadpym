import pandas as pd
import re
import unicodedata
from rapidfuzz import process, fuzz

class Normalizer:
    def __init__(self, similarity_threshold=85):
        self.threshold = similarity_threshold
        # Prefixos comuns que "sujam" a descrição e dificultam o match
        self.noise_prefixes = [
            r'^pix\s+recebido\s*-\s*', 
            r'^pix\s+enviado\s*-\s*',
            r'^pagto\s+boleto\s*-\s*',
            r'^compra\s+cartao\s*-\s*',
            r'^ted\s+recebida\s*-\s*',
            r'^doc\s+e\s*-\s*'
        ]

    def _clean_text(self, text):
        """Remove acentos, converte para minúsculas e remove ruído."""
        if not text or pd.isna(text):
            return ""
        
        # 1. Base: minúsculo e sem espaços extras
        text = str(text).lower().strip()
        
        # 2. Remover acentuação
        text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')
        
        # 3. Remover prefixos de transação (ruído)
        for pattern in self.noise_prefixes:
            text = re.sub(pattern, '', text)
            
        # 4. Remover caracteres especiais sobrando, mantendo alfanuméricos e espaços
        text = re.sub(r'[^a-z0-9\s]', '', text)
        
        return text.strip()

    def process_dataframe(self, df):
        """
        Normaliza descrições e agrupa por similaridade (Fuzzy Matching).
        """
        # Aplica limpeza básica
        df['description_normalized'] = df['description'].apply(self._clean_text)
        
        # Lógica de Agrupamento por Similaridade
        unique_descriptions = df['description_normalized'].unique().tolist()
        group_map = {}
        processed = set()
        group_counter = 1

        for desc in unique_descriptions:
            if desc in processed:
                continue
            
            # Encontrar todas as descrições similares no set de únicas
            # O process.extract retorna uma lista de tuplas (texto, score, index)
            matches = process.extract(
                desc, 
                unique_descriptions, 
                scorer=fuzz.WRatio, 
                score_cutoff=self.threshold
            )
            
            group_id = f"grp_{group_counter:03d}"
            for match_text, score, index in matches:
                if match_text not in processed:
                    group_map[match_text] = group_id
                    processed.add(match_text)
            
            group_counter += 1

        # Mapeia os IDs de grupo de volta para o DataFrame
        df['group_id'] = df['description_normalized'].map(group_map)
        
        return df

    def get_groups_summary(self, df):
        """Retorna um resumo estatístico por grupo."""
        summary = df.groupby('group_id').agg({
            'description_normalized': 'first', # Nome canônico
            'description': lambda x: list(set(x)), # Variações originais
            'amount': ['sum', 'count']
        })
        return summary

if __name__ == "__main__":
    # EXEMPLO DE USO COM DADOS FICTÍCIOS
    normalizer = Normalizer(similarity_threshold=85)

    data = {
        'description': [
            'PIX RECEBIDO - MERCADO LIVRE SA',
            'Comp. Cartao - MercadoLivre',
            'PAGTO BOLETO - IFOOD.COM AGENCIA',
            'IFOOD.COM',
            'UBER TRIP HELP',
            'UBER PENDENTE',
            'CONTA DE LUZ'
        ],
        'amount': [150.0, 45.0, 89.0, 42.0, 25.0, 30.0, 120.0]
    }

    df_test = pd.DataFrame(data)

    print("--- Processando Normalização e Agrupamento ---")
    df_processed = normalizer.process_dataframe(df_test)

    # Exibindo resultado
    cols_to_show = ['description', 'description_normalized', 'group_id']
    print(df_processed[cols_to_show])

    print("\n--- Resumo de Grupos (Fuzzy Match) ---")
    # Verificando se Mercado Livre e iFood foram agrupados corretamente
    for gid, group in df_processed.groupby('group_id'):
        names = group['description'].unique()
        print(f"ID: {gid} | Representante: {group['description_normalized'].iloc[0]} | Variações: {list(names)}")