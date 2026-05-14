import pandas as pd

class Analyzer:
    def __init__(self):
        pass

    def calculate_impact(self, df):
        if df is None or df.empty:
            return {
                "expense_ranking": [],
                "income_ranking": [],
                "total_expense": 0,
                "total_income": 0
            }

        # Descobre qual coluna de valor existe
        if 'amount' in df.columns:
            col_valor = 'amount'
        elif 'value' in df.columns:
            col_valor = 'value'
        else:
            # Se não existir nenhuma coluna de valor
            return {
                "expense_ranking": [],
                "income_ranking": [],
                "total_expense": 0,
                "total_income": 0
            }

        # Cria a coluna 'type' caso não exista
        if 'type' not in df.columns:
            df['type'] = df[col_valor].apply(
                lambda x: 'expense' if x < 0 else 'income'
            )

        # 1. Separar os dados por tipo
        expenses_df = df[df['type'] == 'expense'].copy()
        income_df = df[df['type'] == 'income'].copy()

        # 2. Calcular totais
        total_expenses = abs(expenses_df[col_valor].sum())
        total_income = abs(income_df[col_valor].sum())

        results = {
            "expense_ranking": [],
            "income_ranking": [],
            "totals": {
                "expense": total_expenses,
                "income": total_income,
                "balance": total_income - total_expenses
            }
        }

        # 3. Gerar Ranking de Despesas
        if not expenses_df.empty:
            # Agrupa por descrição normalizada (ou group_id se preferir)
            exp_group = expenses_df.groupby('description_normalized')['amount'].agg(['sum', 'count'])
            exp_group['abs_sum'] = exp_group['sum'].abs()
            exp_group['percentage'] = (exp_group['abs_sum'] / total_expenses) * 100
            
            # Ordenar pelos top 10 de maior impacto
            top_expenses = exp_group.sort_values(by='abs_sum', ascending=False).head(10)
            
            for name, row in top_expenses.iterrows():
                results["expense_ranking"].append({
                    "entity": name.title(),
                    "value": float(row['abs_sum']),
                    "percentage": round(float(row['percentage']), 2),
                    "occurrences": int(row['count'])
                })

        # 4. Gerar Ranking de Receitas
        if not income_df.empty:
            inc_group = income_df.groupby('description_normalized')['amount'].agg(['sum', 'count'])
            inc_group['percentage'] = (inc_group['sum'] / total_income) * 100
            
            top_income = inc_group.sort_values(by='sum', ascending=False).head(10)
            
            for name, row in top_income.iterrows():
                results["income_ranking"].append({
                    "entity": name.title(),
                    "value": float(row['sum']),
                    "percentage": round(float(row['percentage']), 2),
                    "occurrences": int(row['count'])
                })

        return results

    def print_report(self, results):
        """Imprime um relatório formatado no console."""
        print("\n" + "="*40)
        print("      RELATÓRIO DE IMPACTO FINANCEIRO")
        print("="*40)
        
        print(f"\nTOTAL RECEITAS: R$ {results['totals']['income']:,.2f}")
        print(f"TOTAL DESPESAS: R$ {results['totals']['expense']:,.2f}")
        print(f"SALDO FINAL:    R$ {results['totals']['balance']:,.2f}")
        
        print("\n--- TOP 10 DESPESAS (POR IMPACTO %) ---")
        for i, item in enumerate(results['expense_ranking'], 1):
            print(f"{i}. {item['entity']:.<25} R$ {item['value']:>8.2f} ({item['percentage']:>5}%)")

        print("\n--- TOP 10 RECEITAS (POR IMPACTO %) ---")
        for i, item in enumerate(results['income_ranking'], 1):
            print(f"{i}. {item['entity']:.<25} R$ {item['value']:>8.2f} ({item['percentage']:>5}%)")
        print("="*40)

if __name__ == "__main__":
    # EXEMPLO DE USO
    data = {
        'description_normalized': ['uber', 'ifood', 'supermercado', 'uber', 'salario', 'aluguel', 'ifood'],
        'amount': [-25.0, -80.0, -450.0, -35.0, 5000.0, -1200.0, -40.0],
        'type': ['expense', 'expense', 'expense', 'expense', 'income', 'expense', 'expense']
    }
    df_test = pd.DataFrame(data)
    
    analyzer = Analyzer()
    stats = analyzer.calculate_impact(df_test)
    analyzer.print_report(stats)