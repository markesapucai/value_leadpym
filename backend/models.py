from extensions import db
import datetime

class User(db.Model):
    __tablename__ = 'users' # Nome da tabela no banco de dados
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    # Relacionamento: Um usuário pode ter muitas regras de categorização
    rules = db.relationship('CategorizationRule', back_populates='user', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f'<User {self.email}>'

class CategorizationRule(db.Model):
    __tablename__ = 'categorization_rules'
    
    id = db.Column(db.Integer, primary_key=True)
    entity_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    
    # Chave Estrangeira: Liga esta regra a um usuário específico
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Relacionamento: Define que esta regra pertence a um 'User'
    user = db.relationship('User', back_populates='rules')

    def __repr__(self):
        return f'<Rule {self.entity_name} -> {self.category}>'