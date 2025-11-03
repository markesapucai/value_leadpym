# Em: backend/models.py (VERSÃO V4.0 - COM METAS OKR)

from extensions import db
import datetime

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    transactions = db.relationship('Transaction', back_populates='user', lazy=True, cascade="all, delete-orphan")
    rules = db.relationship('CategorizationRule', back_populates='user', lazy=True, cascade="all, delete-orphan")
    category_types = db.relationship('CategoryType', back_populates='user', lazy=True, cascade="all, delete-orphan")
    
    # --- [NOVO V4.0] ---
    # Adiciona a relação com as Metas
    metas = db.relationship('Meta', back_populates='user', lazy=True, cascade="all, delete-orphan")
    # --- [FIM DA MUDANÇA] ---

# ====================================================================
# --- MODELO DE TRANSAÇÕES (Sem alterações) ---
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

    def __repr__(self):
        return f'<CategoryType {self.category_name} = {self.type}>'

# ====================================================================
# --- [NOVO MODELO V4.0] TABELA DE METAS (OKR) ---
# ====================================================================
class Meta(db.Model):
    """
    Armazena as metas (objetivos) financeiros do usuário para um período.
    Ex: Meta de 'receitaTotal' para 'this_month' é '30000'
    """
    __tablename__ = 'metas'
    id = db.Column(db.Integer, primary_key=True)
    
    # O nome do KPI, ex: "receitaTotal", "lucroLiquido", "custosFixos"
    kpi_name = db.Column(db.String(100), nullable=False, index=True)
    
    # O período da meta, ex: "this_month", "last_90_days"
    period = db.Column(db.String(50), nullable=False, index=True)
    
    # O valor alvo que o usuário quer atingir
    target_value = db.Column(db.Float, nullable=False)
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', back_populates='metas')

    # Garante que um usuário só pode ter UMA meta por KPI e por PERÍODO
    __table_args__ = (db.UniqueConstraint('user_id', 'kpi_name', 'period', name='_user_kpi_period_uc'),)

    def __repr__(self):
        return f'<Meta {self.user_id} | {self.kpi_name} ({self.period}) = {self.target_value}>'
