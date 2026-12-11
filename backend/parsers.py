import pandas as pd
import numpy as np
import re
import os

class BankParser:
    def __init__(self):
        # Mapeamento de termos para normalização de colunas
        self.column_patterns = {
            'date': ['data', 'date', 'dia', 'lancamento', 'lançamento'],
            'description': ['descricao', 'descrica', 'descriçao', 'detalhes', 'historico', 'estabelecimento'],
            'category_orig': ['categoria', 'classificacao', 'classificaçao'],
            'amount_single': ['valor', 'valorrs', 'total', 'montante'],
            'amount_debt': ['debito', 'debit', 'saida', 'despesa'],
            'amount_credit': ['credito', 'credit', 'entrada', 'receita'],
            'type_indicator': ['tipo', 'tipolancamento', 'delancam']
        }

    def _normalize_col_name(self, name):
        """Normaliza nomes de colunas para facilitar o mapeamento."""
        s = str(name).lower().strip()
        s = re.sub(r'[áàâã]', 'a', s)
        s = re.sub(r'[éèê]', 'e', s)
        s = re.sub(r'[íìî]', 'i', s)
        s = re.sub(r'[óòôõ]', 'o', s)
        s = re.sub(r'[úùû]', 'u', s)
        s = re.sub(r'ç', 'c', s)
        s = re.sub(r'[^a-z0-9]', '', s)
        return s

    def _smart_value_convert(self, val):
        """Converte strings de moeda (R$ 1.234,56 ou (10,00)) em float."""
        if pd.isna(val) or str(val).strip() == '':
            return np.nan
        
        s = str(val).strip().replace('R$', '').strip()
        
        # Trata formato contábil com parênteses: (100,00) -> -100.00
        is_negative = False
        if s.startswith('(') and s.endswith(')'):
            is_negative = True
            s = s.replace('(', '').replace(')', '')

        # Resolve separadores de milhar/decimal
        last_dot = s.rfind('.')
        last_comma = s.rfind(',')
        if last_comma > last_dot: 
            s = s.replace('.', '').replace(',', '.')
        elif last_dot > last_comma: 
            s = s.replace(',', '')
        
        try:
            num = float(re.sub(r'[^\d.-]', '', s))
            return -abs(num) if is_negative else num
        except:
            return np.nan

    def detect_mapping(self, df):
        """Detecta quais colunas do DF original correspondem aos nossos campos."""
        cols_norm = {self._normalize_col_name(c): c for c in df.columns}
        mapping = {}

        for target, patterns in self.column_patterns.items():
            for p in patterns:
                if p in cols_norm:
                    mapping[target] = cols_norm[p]
                    break
        return mapping

    def parse(self, filepath):
        """Lê o arquivo e retorna um DataFrame padronizado."""
        ext = os.path.splitext(filepath)[1].lower()
        
        try:
            if ext == '.xlsx':
                df_raw = pd.read_excel(filepath, dtype=str)
            else:
                # Tenta ler CSV com detecção automática de separador
                try:
                    df_raw = pd.read_csv(filepath, dtype=str, sep=None, engine='python', encoding='utf-8-sig')
                except UnicodeDecodeError:
                    df_raw = pd.read_csv(filepath, dtype=str, sep=None, engine='python', encoding='latin1')
        except Exception as e:
            return None, [f"Erro ao ler arquivo: {str(e)}"]

        mapping = self.detect_mapping(df_raw)
        
        # Validação mínima
        if 'date' not in mapping or 'description' not in mapping:
            return None, ["Não foi possível encontrar as colunas de Data ou Descrição."]

        if not (('amount_debt' in mapping and 'amount_credit' in mapping) or 'amount_single' in mapping):
            return None, ["Não foi possível encontrar uma coluna de valor ou as colunas de débito e crédito."]

        parsed_data = []
        descartadas = 0
        for _, row in df_raw.iterrows():
            try:
                # 1. Extração de Data
                dt = pd.to_datetime(row[mapping['date']], dayfirst=True, errors='coerce')
                if pd.isna(dt):
                    descartadas += 1
                    continue

                # 2. Extração de Valor e Tipo
                val = np.nan
                # Caso A: Colunas separadas de Débito e Crédito
                if 'amount_debt' in mapping and 'amount_credit' in mapping:
                    d = self._smart_value_convert(row[mapping['amount_debt']])
                    c = self._smart_value_convert(row[mapping['amount_credit']])
                    if pd.notna(d) and d != 0: val = -abs(d)
                    elif pd.notna(c) and c != 0: val = abs(c)
                
                # Caso B: Coluna única de valor
                elif 'amount_single' in mapping:
                    val = self._smart_value_convert(row[mapping['amount_single']])
                    # Ajusta sinal baseado em coluna de tipo, se existir
                    if 'type_indicator' in mapping:
                        t_ind = str(row[mapping['type_indicator']]).lower()
                        if any(x in t_ind for x in ['saida', 'deb', 'pag', 'desp']):
                            val = -abs(val)
                        elif any(x in t_ind for x in ['entr', 'cre', 'receb']):
                            val = abs(val)

                if pd.isna(val) or val == 0 or not np.isfinite(val):
                    descartadas += 1
                    continue

                parsed_data.append({
                    'date': dt,
                    'description': str(row[mapping['description']]),
                    'amount': val,
                    'type': 'expense' if val < 0 else 'income'
                })
            except (ValueError, TypeError, KeyError):
                descartadas += 1
                continue

        if not parsed_data:
            return None, [f"Nenhuma transação válida encontrada; {descartadas} linhas descartadas."]

        df_final = pd.DataFrame(parsed_data)
        return df_final, [f"{len(df_raw)} linhas lidas; {len(df_final)} válidas; {descartadas} descartadas por data ou valor inválido/zero."]

# --- INTERFACE PÚBLICA (MANTIDA) ---
def parse_universal_extrato(caminho_arquivo, mapeamento_manual=None):
    """
    Interface pública para manter compatibilidade.
    Ignora 'mapeamento_manual' se a detecção automática funcionar.
    """
    parser = BankParser()
    return parser.parse(caminho_arquivo)

if __name__ == "__main__":
    # Teste rápido
    # Criando um CSV fictício para teste
    test_file = 'test_extrato.csv'
    with open(test_file, 'w') as f:
        f.write("Data;Historico;Valor\n")
        f.write("01/05/2026;PIX ENVIADO - UBER;15,50\n")
        f.write("02/05/2026;PIX RECEBIDO - SALARIO;5000,00\n")
        f.write("03/05/2026;PAGTO BOLETO NETFLIX;55,90\n")

    df, logs = parse_universal_extrato(test_file)
    if df is not None:
        print(df)
        print(logs)
    
    if os.path.exists(test_file): os.remove(test_file)