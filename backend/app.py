import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import pandas as pd
import traceback
from ai_handler import get_column_mapping_from_ai
from parsers import parse_universal_extrato
from o_script_universal import analisar_fluxo_de_caixa

# Nossas novas importações para o sistema V3
from extensions import db
from models import User, CategorizationRule
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, JWTManager

# Carrega as variáveis de ambiente (do arquivo .env)
load_dotenv()

app = Flask(__name__)
CORS(
    app,
    resources={r"/*": {"origins": "*"}},
    allow_headers=["Authorization", "Content-Type"],
    supports_credentials=True
)

# Configuração do Banco de Dados
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Configuração do JWT (O segurança dos crachás)
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'default-super-secret-key')
app.config["JWT_TOKEN_LOCATION"] = ["headers"]

# Conecta nossas ferramentas ao app
db.init_app(app)
jwt = JWTManager(app)

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({"msg": "Email e senha são obrigatórios"}), 400

    # Verifica no banco de dados se o usuário já existe
    if User.query.filter_by(email=email).first():
        return jsonify({"msg": "Este email já está cadastrado"}), 409 # 409 Conflict

    # Criptografa a senha para segurança máxima
    hashed_password = generate_password_hash(password)

    # Cria o novo usuário e salva no banco de dados
    new_user = User(email=email, password_hash=hashed_password)
    db.session.add(new_user)
    db.session.commit()

    return jsonify({"msg": "Usuário criado com sucesso!"}), 201 # 201 Created

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    # Procura o usuário no banco de dados pelo email
    user = User.query.filter_by(email=email).first()

    # Verifica se o usuário existe E se a senha fornecida bate com a senha criptografada no banco
    if user and check_password_hash(user.password_hash, password):
        # Se tudo estiver certo, cria o "crachá" de acesso (token)
        access_token = create_access_token(identity=str(user.id))
        return jsonify(access_token=access_token)

    # Se o usuário não existir ou a senha estiver errada, retorna erro
    return jsonify({"msg": "Email ou senha inválidos"}), 401 # 401 Unauthorized

@app.route('/upload', methods=['POST'])
@jwt_required()
def upload_extrato():
    current_user_id = get_jwt_identity()
    print(f"--- Rota /upload acessada pelo usuário ID: {current_user_id} ---")

    try:
        arquivos = request.files.getlist('extratos[]')
        if not arquivos or (len(arquivos) == 1 and arquivos[0].filename == ''):
            return jsonify({"erro": "Nenhum arquivo enviado"}), 400
            
        saldo_inicial_str = request.form.get('saldo_inicial', '0')
        saldo_inicial = float(saldo_inicial_str.replace(',', '.'))

        os.makedirs("temp", exist_ok=True)
        caminhos_temporarios = []
        lista_de_dataframes = []
        avisos_consolidados = []

        for i, arquivo in enumerate(arquivos):
            caminho_temporario = os.path.join("temp", f"{current_user_id}_{i}_{arquivo.filename}")
            arquivo.save(caminho_temporario)
            caminhos_temporarios.append(caminho_temporario)

            MODO_DESENVOLVEDOR = os.getenv('MODO_DEV', 'False').lower() == 'true'
            mapeamento_colunas = {}

            if MODO_DESENVOLVEDOR:
                mapeamento_colunas = { "data": "Data", "descricao": "Lançamento", "valor": "Valor" }
            else:
                if arquivo.filename.lower().endswith('.xlsx'):
                    df_amostra = pd.read_excel(caminho_temporario, nrows=10, dtype=str)
                else:
                    df_amostra = pd.read_csv(caminho_temporario, nrows=10, dtype=str, sep=None, engine='python')
                
                amostra_csv = df_amostra.to_csv(index=False)
                mapeamento_colunas = get_column_mapping_from_ai(amostra_csv)

            if "erro" in mapeamento_colunas:
                avisos_consolidados.append(f"Falha ao processar '{arquivo.filename}': {mapeamento_colunas.get('erro', 'Erro desconhecido da IA')}")
                continue
            
            df_limpo, avisos_arquivo = parse_universal_extrato(caminho_temporario, mapeamento_colunas)
            avisos_consolidados.extend(avisos_arquivo)

            if df_limpo is not None and not df_limpo.empty:
                lista_de_dataframes.append(df_limpo)
    
        if not lista_de_dataframes:
            return jsonify({"erro": "Nenhum dos arquivos enviados pôde ser processado.", "avisos": avisos_consolidados}), 400

        df_consolidado = pd.concat(lista_de_dataframes, ignore_index=True).sort_values(by='Data').reset_index(drop=True)
        
        resultado_analise = analisar_fluxo_de_caixa(df_consolidado, saldo_inicial, user_id=current_user_id)
        
        return jsonify({ "analise": resultado_analise, "avisos": avisos_consolidados })

    except Exception as e:
        tb_str = traceback.format_exc()
        print(f"--- ERRO CRÍTICO NA ROTA UPLOAD ---\n{tb_str}\n---------------------------------")
        return jsonify({"erro": "Ocorreu um erro crítico no servidor.", "traceback": tb_str}), 500
    finally:
        for caminho in caminhos_temporarios:
            if os.path.exists(caminho):
                os.remove(caminho)

@app.route('/salvar-regras', methods=['POST'])
@jwt_required()
def salvar_regras():
    current_user_id = get_jwt_identity()
    nova_regra = request.json

    if not nova_regra or 'entidade' not in nova_regra or 'categoria' not in nova_regra:
        return jsonify({"status": "erro", "mensagem": "Dados da regra inválidos"}), 400

    try:
        # Procura por uma regra existente para essa entidade E para este usuário
        rule = CategorizationRule.query.filter_by(
            user_id=current_user_id, 
            entity_name=nova_regra['entidade']
        ).first()

        if rule:
            # Se a regra já existe, apenas atualiza a categoria
            rule.category = nova_regra['categoria']
        else:
            # Se não existe, cria uma nova regra
            rule = CategorizationRule(
                entity_name=nova_regra['entidade'],
                category=nova_regra['categoria'],
                user_id=current_user_id
            )
            db.session.add(rule)

        db.session.commit()
        return jsonify({"status": "sucesso", "mensagem": "Regra salva com sucesso!"})

    except Exception as e:
        db.session.rollback() # Desfaz a operação em caso de erro
        print(f"--- ERRO AO SALVAR REGRA: {e} ---")
        return jsonify({"status": "erro", "mensagem": "Falha ao salvar a regra no banco de dados."}), 500

# --- 3. COMANDOS DE TERMINAL ---

@app.cli.command("create-db")
def create_db():
    with app.app_context():
        db.create_all()
    print("Banco de dados inicializado!")

# --- 4. INICIALIZAÇÃO DO SERVIDOR ---

if __name__ == '__main__':
    app.run(debug=True)