import pandas as pd
from datetime import datetime
from rules_engine import RulesEngine

class Reviewer:
    def __init__(self, rules_engine: RulesEngine):
        self.engine = rules_engine

    def approve_transaction(self, df, transaction_id, category=None):
        """
        Aprova um lançamento individual. 
        Cria uma regra baseada na descrição normalizada para futuras ocorrências.
        """
        if transaction_id not in df.index:
            return df, "ID de transação não encontrado."

        row = df.loc[transaction_id]
        pattern = row['description_normalized']
        category = category or row['category']
        type_override = row['type']

        # Atualiza no DataFrame
        df.at[transaction_id, 'status'] = 'auto'
        df.at[transaction_id, 'category'] = category

        # Persiste como regra aprovada
        self.engine.add_rule(
            pattern=pattern,
            category=category,
            is_approved=True,
            type_override=type_override
        )
        
        return df, f"Transação '{pattern}' aprovada e regra criada."

    def approve_batch(self, df, transaction_type):
        """
        Aprova todos os lançamentos de um tipo específico (income/expense) 
        que estão com status 'suggestion'.
        """
        mask = (df['type'] == transaction_type) & (df['status'] == 'suggestion')
        count = 0
        
        # Para cada item no lote, transformamos a sugestão em regra aprovada
        for idx in df[mask].index:
            df, _ = self.approve_transaction(df, idx)
            count += 1
            
        return df, f"Aprovação em lote concluída: {count} itens de '{transaction_type}' aprovados."

    def move_transaction_type(self, df, transaction_id, new_type):
        """
        Move um lançamento de 'income' para 'expense' ou vice-versa.
        Útil para corrigir erros de interpretação do banco (ex: estornos).
        """
        if transaction_id not in df.index:
            return df, "ID não encontrado."
        
        if new_type not in ['income', 'expense']:
            return df, "Tipo inválido. Use 'income' ou 'expense'."

        df.at[transaction_id, 'type'] = new_type
        
        # Ao mover o tipo, também forçamos a atualização da regra para o futuro
        pattern = df.loc[transaction_id, 'description_normalized']
        category = df.loc[transaction_id, 'category']
        
        self.engine.add_rule(
            pattern=pattern,
            category=category,
            is_approved=True,
            type_override=new_type
        )

        return df, f"Tipo da transação alterado para {new_type} e regra atualizada."

    def reject_suggestion(self, df, transaction_id):
        """
        Rejeita uma sugestão da IA/Regras e coloca em estado de revisão manual.
        """
        if transaction_id not in df.index:
            return df, "ID não encontrado."

        df.at[transaction_id, 'status'] = 'review'
        df.at[transaction_id, 'category'] = 'Sem Categoria'
        df.at[transaction_id, 'rule_id'] = None
        
        return df, "Sugestão rejeitada. Item movido para revisão manual."

if __name__ == "__main__":
    # EXEMPLO DE USO
    from rules_engine import RulesEngine
    
    # Simulação de um DataFrame já processado
    engine = RulesEngine()
    data = {
        'description_normalized': ['uber trip', 'estorno compra', 'unknown shop'],
        'category': ['Transporte', 'Sem Categoria', 'Sem Categoria'],
        'type': ['expense', 'expense', 'expense'],
        'status': ['suggestion', 'review', 'review']
    }
    df_test = pd.DataFrame(data)
    
    reviewer = Reviewer(engine)

    print("--- Antes da Revisão ---")
    print(df_test)

    # 1. Aprovar uma sugestão
    df_test, msg1 = reviewer.approve_transaction(df_test, 0)
    
    # 2. Corrigir um tipo (Estorno de despesa vira receita)
    df_test, msg2 = reviewer.move_transaction_type(df_test, 1, 'income')

    print("\n--- Após Revisão ---")
    print(df_test)
    print(f"\nLogs: {msg1} | {msg2}")