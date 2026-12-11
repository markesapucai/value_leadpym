# Em: backend/models.py (VERSÃO V5.5 - COM SPLIT DE TRANSAÇÃO)

from extensions import db
import datetime

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    transactions = db.relationship('Transaction', back_populates='user', lazy=True, cascade="all, delete-orphan",
                                    primaryjoin="and_(User.id==Transaction.user_id, Transaction.parent_transaction_id==None)") # Mostra apenas 'pais' ou 'normais'
    
    rules = db.relationship('CategorizationRule', back_populates='user', lazy=True, cascade="all, delete-orphan")
    category_types = db.relationship('CategoryType', back_populates='user', lazy=True, cascade="all, delete-orphan")
    metas = db.relationship('Meta', back_populates='user', lazy=True, cascade="all, delete-orphan")
    orcamentos = db.relationship('Orcamento', back_populates='user', lazy=True, cascade="all, delete-orphan")

# ====================================================================
# --- MODELO DE TRANSAÇÕES (ATUALIZADO V5.6 - ENGINE DE INTELIGÊNCIA) ---
# ====================================================================
class Transaction(db.Model):
    __tablename__ = 'transactions'
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, index=True) 
    description = db.Column(db.String(500), nullable=False)
    value = db.Column(db.Float, nullable=False)
    entity = db.Column(db.String(200), index=True) 
    category = db.Column(db.String(100), default="Sem Categoria", index=True) 
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='transactions')

    # --- [CONEXÃO ENGINE] CAMPOS PARA RASTREABILIDADE E ENGENHARIA DE CONFIANÇA ---
    confidence_level = db.Column(db.String(50), default="NENHUMA")
    matched_keyword = db.Column(db.String(100), nullable=True)
    classification_rule = db.Column(db.String(255), nullable=True)

    # --- [V5.5] Colunas para o "Bisturi" (Split) ---
    is_split = db.Column(db.Boolean, default=False, nullable=False, index=True)
    parent_transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id'), nullable=True, index=True)
    
    children = db.relationship(
        'Transaction',
        backref=db.backref('parent', remote_side=[id]),
        lazy=True,
        cascade="all, delete-orphan",
        single_parent=True
    )

    __table_args__ = (db.UniqueConstraint('date', 'description', 'value', 'user_id', 'parent_transaction_id', name='_user_transaction_split_uc'),)

    def __repr__(self):
        return f'<Transaction {self.id} | {self.description[:30]} | {self.value}>'

    # Método auxiliar para facilitar o retorno JSON no padrão do seu front
    def to_dict(self):
        return {
            "id": self.id,
            "id_transacao": self.id, # Para evitar problemas de compatibilidade
            "Data": self.date.strftime('%Y-%m-%d') if self.date else None,
            "Descrição": self.description,
            "Entidade": self.entity,
            "Categoria": self.category,
            "Valor": float(self.value),
            "is_split": self.is_split,
            "parent_transaction_id": self.parent_transaction_id,
            "confidence_level": self.confidence_level,
            "matched_keyword": self.matched_keyword,
            "classification_rule": self.classification_rule
        }
# ====================================================================

# --- MODELO DE REGRAS (Sem alterações) ---
class CategorizationRule(db.Model):
    __tablename__ = 'categorization_rules'
    id = db.Column(db.Integer, primary_key=True)
    entity_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='rules')

# --- MODELO DE TIPOS DE CATEGORIA (Sem alterações) ---
class CategoryType(db.Model):
    __tablename__ = 'category_types'
    id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50), nullable=False) 
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='category_types')
    __table_args__ = (db.UniqueConstraint('category_name', 'user_id', name='_user_category_type_uc'),)

# --- MODELO DE METAS (Sem alterações) ---
class Meta(db.Model):
    __tablename__ = 'metas'
    id = db.Column(db.Integer, primary_key=True)
    kpi_name = db.Column(db.String(100), nullable=False, index=True)
    period = db.Column(db.String(50), nullable=False, index=True)
    target_value = db.Column(db.Float, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='metas')
    __table_args__ = (db.UniqueConstraint('user_id', 'kpi_name', 'period', name='_user_kpi_period_uc'),)

# --- MODELO DE ORÇAMENTO (Sem alterações) ---
class Orcamento(db.Model):
    __tablename__ = 'orcamentos'
    id = db.Column(db.Integer, primary_key=True)
    item_name = db.Column(db.String(100), nullable=False, index=True) # Ex: 'receitaTotal' ou 'Fornecedores'
    period = db.Column(db.String(50), nullable=False, index=True)
    budget_value = db.Column(db.Float, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='orcamentos')
    __table_args__ = (db.UniqueConstraint('user_id', 'item_name', 'period', name='_user_budget_item_uc'),)

class BankAccount(db.Model):
    """Conta informada pelo usuário; não pressupõe integração bancária."""
    __tablename__ = 'bank_accounts'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    __table_args__ = (db.UniqueConstraint('user_id', 'name', name='uq_bank_account_user_name'),)


class BankStatement(db.Model):
    """Origem de um arquivo importado e saldo declarado antes dos lançamentos."""
    __tablename__ = 'bank_statements'
    id = db.Column(db.Integer, primary_key=True)
    account_id = db.Column(db.Integer, db.ForeignKey('bank_accounts.id'), nullable=False, index=True)
    file_digest = db.Column(db.String(64), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    opening_date = db.Column(db.Date, nullable=True)
    opening_balance = db.Column(db.Numeric(18, 2), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow, nullable=False)
    __table_args__ = (db.UniqueConstraint('account_id', 'file_digest', name='uq_statement_account_digest'),)


class StatementTransaction(db.Model):
    """Vínculo aditivo para não alterar nem atribuir conta a transações antigas."""
    __tablename__ = 'statement_transactions'
    id = db.Column(db.Integer, primary_key=True)
    statement_id = db.Column(db.Integer, db.ForeignKey('bank_statements.id'), nullable=False, index=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id'), nullable=False, unique=True)