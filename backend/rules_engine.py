import pandas as pd
import json
import os
from datetime import datetime

class RulesEngine:
    def __init__(self, rules_path='rules.json'):
        self.rules_path = rules_path
        self.rules = self._load_rules()

    def _load_rules(self):
        """Carrega as regras do arquivo JSON ou cria o padrão inicial."""
        if not os.path.exists(self.rules_path):
            default_rules = [
                {"id": 1, "pattern": "agua", "category": "Despesa Fixa", "type_override": "expense", "is_approved": True, "created_at": "2024-01-01T00:00:00"},
                {"id": 2, "pattern": "energia", "category": "Despesa Fixa", "type_override": "expense", "is_approved": True, "created_at": "2024-01-01T00:00:00"},
                {"id": 3, "pattern": "ifood", "category": "Alimentação", "type_override": "expense", "is_approved": True, "created_at": "2024-01-01T00:00:00"},
                {"id": 4, "pattern": "uber", "category": "Transporte", "type_override": "expense", "is_approved": True, "created_at": "2024-01-01T00:00:00"},
                {"id": 5, "pattern": "netflix", "category": "Assinatura", "type_override": "expense", "is_approved": True, "created_at": "2024-01-01T00:00:00"},
                {"id": 6, "pattern": "spotify", "category": "Assinatura", "type_override": "expense", "is_approved": True, "created_at": "2024-01-01T00:00:00"}
            ]
            self._save_rules_to_disk(default_rules)
            return default_rules
        
        with open(self.rules_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _save_rules_to_disk(self, rules):
        with open(self.rules_path, 'w', encoding='utf-8') as f:
            json.dump(rules, f, indent=4, ensure_ascii=False)

    def apply_rules(self, df):
        """
        Aplica as regras de categorização ao DataFrame.
        Espera que o DF já tenha a coluna 'description_normalized'.
        """
        # Inicializa as colunas de saída
        df['category'] = 'Sem Categoria'
        df['status'] = 'review'
        df['rule_id'] = None

        # Ordenar regras: priorizar as aprovadas sobre sugestões
        sorted_rules = sorted(self.rules, key=lambda x: x['is_approved'], reverse=True)

        for index, row in df.iterrows():
            desc = str(row['description_normalized']).lower()
            
            for rule in sorted_rules:
                if rule['pattern'].lower() in desc:
                    df.at[index, 'category'] = rule['category']
                    df.at[index, 'rule_id'] = rule['id']
                    df.at[index, 'status'] = 'auto' if rule['is_approved'] else 'suggestion'
                    
                    # Sobrescrita de tipo (Ex: Estorno que o banco leu como despesa mas é receita)
                    if rule.get('type_override'):
                        df.at[index, 'type'] = rule['type_override']
                    
                    break # Para na primeira regra encontrada (match prioritário)

        return df

    def add_rule(self, pattern, category, is_approved=True, type_override=None):
        """Adiciona uma nova regra ao banco de dados local."""
        new_id = max([r['id'] for r in self.rules], default=0) + 1
        new_rule = {
            "id": new_id,
            "pattern": pattern.lower(),
            "category": category,
            "type_override": type_override,
            "is_approved": is_approved,
            "created_at": datetime.now().isoformat()
        }
        self.rules.append(new_rule)
        self._save_rules_to_disk(self.rules)
        return new_id

if __name__ == "__main__":
    # Exemplo de teste independente
    engine = RulesEngine()
    
    data = {
        'description_normalized': ['pagto neflix mensal', 'pix recebido agua luz', 'uber trip help', 'compra misteriosa'],
        'type': ['expense', 'income', 'expense', 'expense']
    }
    test_df = pd.DataFrame(data)
    
    print("--- Antes da Categorização ---")
    print(test_df)
    
    result_df = engine.apply_rules(test_df)
    
    print("\n--- Após Categorização ---")
    print(result_df[['description_normalized', 'category', 'status', 'type']])