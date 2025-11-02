# Em: backend/models.py (VERSÃO V3.3 - LIMPA E FOCADA)

from extensions import db
import datetime

# --- [REMOVIDO] ---
# Tabela de associação product_rule_association foi removida.
# --- [FIM DA REMOÇÃO] ---

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    transactions = db.relationship('Transaction', back_populates='user', lazy=True, cascade="all, delete-orphan")
    rules = db.relationship('CategorizationRule', back_populates='user', lazy=True, cascade="all, delete-orphan")
    
    # --- [REMOVIDO] ---
    # products = db.relationship('Product', ...) foi removido.
    # --- [FIM DA REMOÇÃO] ---
    
    category_types = db.relationship('CategoryType', back_populates='user', lazy=True, cascade="all, delete-orphan")

# ====================================================================
# --- NOSSO NOVO MODELO: O CORAÇÃO DO HISTÓRICO FINANCEIRO ---
# ====================================================================
class Transaction(db.Model):
    __tablename__ = 'transactions'
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, index=True) 
    description = db.Column(db.String(500), nullable=False)
    value = db.Column(db.Float, nullable=False)
    entity = db.Column(db.String(200), index=True) 
    category = db.Column(db.String(100), index=True) 
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='transactions')

    __table_args__ = (db.UniqueConstraint('date', 'description', 'value', 'user_id', name='_user_transaction_uc'),)

    def __repr__(self):
        return f'<Transaction {self.id} | {self.date} | {self.description[:30]} | {self.value}>'
# ====================================================================

# --- [REMOVIDO] ---
# A classe Product inteira foi removida.
# --- [FIM DA REMOÇÃO] ---

class CategorizationRule(db.Model):
    __tablename__ = 'categorization_rules'
    id = db.Column(db.Integer, primary_key=True)
    entity_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='rules')
    
    # --- [REMOVIDO] ---
    # products = db.relationship('Product', ...) foi removido.
    # --- [FIM DA REMOÇÃO] ---

# ====================================================================
# --- [MODELO PRINCIPAL] TABELA DE TIPOS DE CATEGORIA ---
# ====================================================================
class CategoryType(db.Model):
    """
    Esta tabela armazena a "natureza" de uma categoria.
    Ex: Categoria 'Fornecedores' é do tipo 'Custo Variável'
        Categoria 'Assinaturas' é do tipo 'Custo Fixo'
        Categoria 'Vendas' é do tipo 'Receita'
    """
    __tablename__ = 'category_types'
    id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), nullable=False)
    
    # O 'type' pode ser 'Receita', 'Custo Variável', ou 'Custo Fixo'
    type = db.Column(db.String(50), nullable=False) 
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='category_types')

    # Garante que um usuário não pode ter a mesma categoria com dois tipos
    __table_args__ = (db.UniqueConstraint('category_name', 'user_id', name='_user_category_type_uc'),)

    def __repr__(self):
        return f'<CategoryType {self.category_name} = {self.type}>'