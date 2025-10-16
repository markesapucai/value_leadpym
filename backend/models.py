# Em: backend/models.py (VERSÃO V3.1 - COM TRANSAÇÕES)

from extensions import db
import datetime

# Tabela de associação: Produto <-> Regra de Categorização (Entidade)
# (Esta tabela permanece igual, pois a lógica de margem de contribuição ainda é necessária)
product_rule_association = db.Table('product_rule_association',
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),
    db.Column('rule_id', db.Integer, db.ForeignKey('categorization_rules.id'), primary_key=True)
)

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    # Adicionando a nova relação com as transações
    transactions = db.relationship('Transaction', back_populates='user', lazy=True, cascade="all, delete-orphan")
    rules = db.relationship('CategorizationRule', back_populates='user', lazy=True, cascade="all, delete-orphan")
    products = db.relationship('Product', back_populates='user', lazy=True, cascade="all, delete-orphan")

# ====================================================================
# --- NOSSO NOVO MODELO: O CORAÇÃO DO HISTÓRICO FINANCEIRO ---
# ====================================================================
class Transaction(db.Model):
    __tablename__ = 'transactions'
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, index=True) # Index para buscas rápidas por data
    description = db.Column(db.String(500), nullable=False)
    value = db.Column(db.Float, nullable=False)
    entity = db.Column(db.String(200), index=True) # Index para buscas rápidas por entidade
    category = db.Column(db.String(100), index=True) # Index para buscas rápidas por categoria
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='transactions')

    # Chave de restrição única: impede que a mesma transação (mesma data, descrição, valor)
    # seja salva duas vezes para o mesmo usuário. Isso é CRUCIAL para evitar duplicatas.
    __table_args__ = (db.UniqueConstraint('date', 'description', 'value', 'user_id', name='_user_transaction_uc'),)

    def __repr__(self):
        return f'<Transaction {self.id} | {self.date} | {self.description[:30]} | {self.value}>'
# ====================================================================

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='products')
    cost_rules = db.relationship('CategorizationRule', secondary=product_rule_association, back_populates='products')

class CategorizationRule(db.Model):
    __tablename__ = 'categorization_rules'
    id = db.Column(db.Integer, primary_key=True)
    entity_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='rules')
    products = db.relationship('Product', secondary=product_rule_association, back_populates='cost_rules')