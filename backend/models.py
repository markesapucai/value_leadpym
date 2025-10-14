from extensions import db
import datetime

# Nova tabela de associação: Produto <-> Regra de Categorização (Entidade)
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
    
    rules = db.relationship('CategorizationRule', back_populates='user', lazy=True, cascade="all, delete-orphan")
    products = db.relationship('Product', back_populates='user', lazy=True, cascade="all, delete-orphan")
    
class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='products')
    
    # RELAÇÃO ATUALIZADA: Um produto agora está ligado a várias regras de custo (entidades)
    cost_rules = db.relationship('CategorizationRule', secondary=product_rule_association, back_populates='products')

class CategorizationRule(db.Model):
    __tablename__ = 'categorization_rules'
    id = db.Column(db.Integer, primary_key=True)
    entity_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='rules')
    
    # RELAÇÃO ATUALIZADA: Uma regra pode estar associada a vários produtos
    products = db.relationship('Product', secondary=product_rule_association, back_populates='cost_rules')

# Removemos o modelo Category, ele não é mais necessário para a margem.