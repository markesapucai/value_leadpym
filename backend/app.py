import os
import pandas as pd
import traceback
import tempfile
import hashlib
from collections import Counter
from decimal import Decimal, InvalidOperation
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func 

# Adicione estas linhas no topo do app.py
from normalizer import Normalizer
from rules_engine import RulesEngine
from analyzer import Analyzer
from reviewer import Reviewer

import math

# --- [ATUALIZADO V5.0] Importa o novo modelo de Orçamento ---
from models import User, CategorizationRule, Transaction, CategoryType, Meta, Orcamento, BankAccount, BankStatement, StatementTransaction
# --- [ATUALIZADO V5.0] Remove a importação da IA obsoleta ---
from ai_handler import gerar_sumario_ia, sugerir_categoria_ia, get_entity_from_ai 
from parsers import parse_universal_extrato, BankParser
from o_script_universal import analisar_fluxo_de_caixa_comparativo
from datetime import datetime, date, timedelta

from extensions import db
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.exceptions import RequestEntityTooLarge
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, JWTManager
from datetime import datetime, date
from dateutil.relativedelta import relativedelta

from o_script_universal import analisar_fluxo_de_caixa
load_dotenv()

# (DEFAULT_CATEGORIES e create_app() sem alterações)
DEFAULT_CATEGORIES = [
    'Receita',
    'Fornecedores',
    'Folha de Pagamento',
    'Impostos',
    'Custo Operacional',
    'Despesa Fixa',
    'Assinaturas',
    'Despesa Pessoal',
    'Outras Despesas'
]

def create_app():
    app = Flask(__name__)
    CORS(app, 
        origins="*", 
        methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"], 
        allow_headers=["Authorization", "Content-Type"], 
        supports_credentials=True
    )

    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY')
    if not app.config['JWT_SECRET_KEY']:
        raise RuntimeError('JWT_SECRET_KEY deve ser configurada antes de iniciar o servidor.')
    app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024
    app.config["JWT_TOKEN_LOCATION"] = ["headers"]
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)

    db.init_app(app)
    jwt = JWTManager(app)

    # --- (Rotas /register, /login, /upload, /dashboard-data - Sem alterações) ---
    @app.route('/register', methods=['POST'])
    def register():
        # (Sem alterações)
        data = request.get_json(silent=True) or {}
        email = data.get('email')
        password = data.get('password')
        if not email or not password:
            return jsonify({"msg": "Email e senha são obrigatórios"}), 400
        if User.query.filter_by(email=email).first():
            return jsonify({"msg": "Este email já está cadastrado"}), 409
        hashed_password = generate_password_hash(password)
        new_user = User(email=email, password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        return jsonify({"msg": "Usuário criado com sucesso!"}), 201

    @app.route('/login', methods=['POST'])
    def login():
        # (Sem alterações)
        data = request.get_json(silent=True) or {}
        email = data.get('email')
        password = data.get('password')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            access_token = create_access_token(identity=str(user.id))
            return jsonify(access_token=access_token)
        return jsonify({"msg": "Email ou senha inválidos"}), 401

    @app.route('/api/accounts', methods=['GET', 'POST'])
    @jwt_required()
    def accounts():
        user_id = get_jwt_identity()
        if request.method == 'GET':
            items = BankAccount.query.filter_by(user_id=user_id).order_by(BankAccount.name).all()
            return jsonify([{"id": item.id, "name": item.name} for item in items])
        data = request.get_json(silent=True) or {}
        name = data.get('name')
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
            return jsonify({"erro": "Informe um nome de conta de até 120 caracteres."}), 400
        name = name.strip()
        if BankAccount.query.filter_by(user_id=user_id, name=name).first():
            return jsonify({"erro": "Já existe uma conta com esse nome."}), 409
        account = BankAccount(user_id=user_id, name=name)
        db.session.add(account)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify({"erro": "Já existe uma conta com esse nome."}), 409
        return jsonify({"id": account.id, "name": account.name}), 201

    @app.route('/api/accounts/<int:account_id>/balance', methods=['GET'])
    @jwt_required()
    def account_balance(account_id):
        user_id = get_jwt_identity()
        account = BankAccount.query.filter_by(id=account_id, user_id=user_id).first()
        if not account:
            return jsonify({"erro": "Conta não encontrada."}), 404
        anchor = BankStatement.query.filter(
            BankStatement.account_id == account.id,
            BankStatement.opening_date.isnot(None),
            BankStatement.opening_date <= date.today()
        ).order_by(BankStatement.opening_date.desc(), BankStatement.id.desc()).first()
        if not anchor:
            return jsonify({"account": account.name, "balance_available": False})
        transactions = db.session.query(Transaction).join(
            StatementTransaction, StatementTransaction.transaction_id == Transaction.id
        ).join(BankStatement, BankStatement.id == StatementTransaction.statement_id).filter(
            BankStatement.account_id == account.id, Transaction.user_id == user_id,
            Transaction.parent_transaction_id.is_(None), Transaction.date >= anchor.opening_date,
            Transaction.date <= date.today()
        ).all()
        movement = sum((Decimal(str(tx.value)) for tx in transactions), Decimal('0'))
        return jsonify({
            "account": account.name, "balance_available": True,
            "opening_date": anchor.opening_date.isoformat(),
            "opening_balance": float(anchor.opening_balance),
            "movement": float(movement),
            "estimated_balance": float(anchor.opening_balance + movement),
            "last_transaction_date": max((tx.date for tx in transactions), default=None).isoformat() if transactions else None,
            "transaction_count": len(transactions)
        })

    @app.route('/upload', methods=['POST'])
    @jwt_required()
    def upload_extrato():
        current_user_id = get_jwt_identity()
        if not current_user_id:
            return jsonify({"erro": "Usuário não identificado"}), 401

        lista_de_dataframes = []
        avisos_consolidados = []
        caminhos_temporarios = []

        try:
            arquivos = request.files.getlist('extratos[]')
            if not arquivos or (len(arquivos) == 1 and arquivos[0].filename == ''): 
                return jsonify({"erro": "Nenhum arquivo enviado"}), 400
                
            raw_account_id = request.form.get('account_id')
            account_id = request.form.get('account_id', type=int)
            if raw_account_id and not account_id:
                return jsonify({"erro": "Conta inválida."}), 400
            account = None
            statement = None
            opening_date = None
            opening_balance = None
            if account_id:
                account = BankAccount.query.filter_by(id=account_id, user_id=current_user_id).first()
                if not account:
                    return jsonify({"erro": "Conta não encontrada."}), 404
                if len(arquivos) != 1:
                    return jsonify({"erro": "Envie um extrato por vez para identificar sua origem."}), 400
                balance_text = request.form.get('opening_balance', '').strip()
                date_text = request.form.get('opening_date', '').strip()
                if bool(balance_text) != bool(date_text):
                    return jsonify({"erro": "Informe saldo e data inicial juntos."}), 400
                if balance_text:
                    try:
                        opening_date = date.fromisoformat(date_text)
                        opening_balance = Decimal(balance_text.replace(',', '.'))
                        if not opening_balance.is_finite() or opening_balance.as_tuple().exponent < -2 or abs(opening_balance) > Decimal('9999999999999999.99'):
                            raise ValueError()
                    except (ValueError, InvalidOperation):
                        return jsonify({"erro": "Saldo ou data inicial inválidos."}), 400

            for arquivo in arquivos:
                ext = os.path.splitext(arquivo.filename or '')[1].lower()
                if ext not in ('.csv', '.xlsx'):
                    return jsonify({"erro": "Use apenas arquivos CSV ou XLSX."}), 400

            os.makedirs("temp", exist_ok=True)
            
            # Instanciando os Motores (Backend Modular)
            parser_tool = BankParser()
            normalizer = Normalizer(similarity_threshold=85)
            # Apontando para o seu arquivo de regras existente
            engine = RulesEngine(rules_path='regras_de_categorizacao.json') 
            
            # --- 1. PARSE ---
            for i, arquivo in enumerate(arquivos):
                ext = os.path.splitext(arquivo.filename)[1].lower()
                with tempfile.NamedTemporaryFile(dir="temp", suffix=ext, delete=False) as temp_file:
                    caminho_temp = temp_file.name
                    caminhos_temporarios.append(caminho_temp)
                    arquivo.save(temp_file)

                if account:
                    with open(caminho_temp, 'rb') as source:
                        digest = hashlib.sha256(source.read()).hexdigest()
                    if BankStatement.query.filter_by(account_id=account.id, file_digest=digest).first():
                        return jsonify({"erro": "Este arquivo já foi importado para esta conta."}), 409

                df_bruto, logs = parser_tool.parse(caminho_temp)
                avisos_consolidados.extend([f"{arquivo.filename}: {log}" for log in logs])
                
                if df_bruto is not None and not df_bruto.empty: 
                    lista_de_dataframes.append(df_bruto)
            
            if not lista_de_dataframes: 
                return jsonify({"erro": "Nenhum arquivo válido.", "avisos": avisos_consolidados}), 400
                
            df_final = pd.concat(lista_de_dataframes, ignore_index=True)

            if account:
                if opening_date and opening_date > df_final['date'].min().date():
                    return jsonify({"erro": "A data inicial deve ser anterior ou igual à primeira transação."}), 400
                statement = BankStatement(account_id=account.id, file_digest=digest,
                    file_name=os.path.basename(arquivo.filename)[:255],
                    opening_date=opening_date, opening_balance=opening_balance)
                db.session.add(statement)
                db.session.flush()

            # --- 2. NORMALIZAR & CATEGORIZAR ---
            df_final = normalizer.process_dataframe(df_final)
            df_final = engine.apply_rules(df_final)

            # --- 3. PERSISTÊNCIA & DEDUPLICAÇÃO ---
            # Consultamos o banco para respeitar o UniqueConstraint do seu Model
            existing_query = db.session.query(Transaction.date, Transaction.description, Transaction.value).filter(
                Transaction.user_id == current_user_id, Transaction.parent_transaction_id.is_(None))
            if account:
                existing_query = existing_query.join(
                    StatementTransaction, StatementTransaction.transaction_id == Transaction.id
                ).join(BankStatement, BankStatement.id == StatementTransaction.statement_id).filter(
                    BankStatement.account_id == account.id)
            existing_counts = Counter((t.date, t.description, t.value) for t in existing_query.all())
            seen_counts = Counter()

            novos_objetos = []
            for _, row in df_final.iterrows():
                # Dados básicos para checar duplicata
                dt_obj = row['date'].date()
                desc_orig = row['description']
                valor = row['amount']
                
                key = (dt_obj, desc_orig, valor)
                seen_counts[key] += 1
                if seen_counts[key] > existing_counts[key]:
                    # Criando a instância do seu Model Transaction
                    nova_transacao = Transaction(
                        date=dt_obj,
                        description=desc_orig,
                        value=valor,
                        entity=row['description_normalized'].title(), # 'uber trip' -> 'Uber Trip'
                        category=row['category'],
                        user_id=current_user_id,
                        is_split=False # Valor padrão do seu Model
                    )
                    novos_objetos.append(nova_transacao)


            if novos_objetos:
                db.session.add_all(novos_objetos)
                db.session.flush()
                if statement:
                    db.session.add_all([StatementTransaction(statement_id=statement.id, transaction_id=tx.id) for tx in novos_objetos])
            if novos_objetos or statement:
                db.session.commit()

            return jsonify({
                "msg": f"Processamento concluído! {len(novos_objetos)} novas transações salvas.",
                "avisos": avisos_consolidados, "descartadas_duplicadas": len(df_final) - len(novos_objetos)
            }), 200

        except IntegrityError:
            db.session.rollback()
            return jsonify({"erro": "Este extrato já foi importado ou há conflito de dados. Atualize a página e tente novamente."}), 409
        except RequestEntityTooLarge:
            return jsonify({"erro": "O envio excede o limite de 10 MB."}), 413
        except Exception as e:
            db.session.rollback()
            print(f"--- ERRO CRÍTICO NO UPLOAD: {traceback.format_exc()} ---")
            return jsonify({"erro": "Erro interno ao processar o extrato."}), 500
        finally:
            # Limpeza de arquivos temporários
            for caminho in caminhos_temporarios:
                if os.path.exists(caminho): os.remove(caminho)

    @app.route('/api/dashboard-data', methods=['GET'])
    @jwt_required()
    def get_dashboard_data():
        current_user_id = get_jwt_identity()
        period = request.args.get('period', 'this_month')
        category_filter = request.args.get('category', None)

        # 1. Definição das Datas
        today = date.today()
        end_date = today
        if period == 'this_month':
            start_date = today.replace(day=1)
        elif period == 'last_month':
            last_month_end = today.replace(day=1) - timedelta(days=1)
            start_date = last_month_end.replace(day=1)
            end_date = last_month_end
        elif period == 'last_90_days':
            start_date = today - timedelta(days=89)
        else:
            start_date = today - timedelta(days=29)

        # 2. Busca de Dados Período ATUAL
        query_atual = Transaction.query.filter(
            Transaction.user_id == current_user_id,
            Transaction.date.between(start_date, end_date),
            Transaction.is_split == False
        )
        if category_filter and category_filter != 'all':
            query_atual = query_atual.filter(Transaction.category == category_filter)
        
        transacoes_atuais_db = query_atual.all()

        # 3. Busca de Dados Período ANTERIOR (para comparação/change)
        period_duration = end_date - start_date
        previous_end_date = start_date - timedelta(days=1)
        previous_start_date = previous_end_date - period_duration

        transacoes_anteriores_db = Transaction.query.filter(
            Transaction.user_id == current_user_id, 
            Transaction.date.between(previous_start_date, previous_end_date),
            Transaction.is_split == False
        ).all()

        # 4. Conversão para DataFrame (O Script Universal precisa de Pandas)
        # Importante: O to_dict() deve garantir que as chaves batam com o que o script espera
        def model_to_dict(obj):
    # Transforma o objeto do banco em dicionário ignorando atributos internos do SQLAlchemy
            return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}

        if transacoes_atuais_db:
            df_atual = pd.DataFrame([model_to_dict(t) for t in transacoes_atuais_db])
        else:
            df_atual = pd.DataFrame()

        if transacoes_anteriores_db:
            df_anterior = pd.DataFrame([model_to_dict(t) for t in transacoes_anteriores_db])
        else:
            df_anterior = pd.DataFrame()

        # 5. CHAMADA DO MOTOR DE ANÁLISE (Script Universal)
        try:
            from o_script_universal import analisar_fluxo_de_caixa_comparativo
            
            resultado = analisar_fluxo_de_caixa_comparativo(
                df_atual=df_atual,
                df_anterior=df_anterior,
                user_id=current_user_id,
                app=app, period_name=period
            )

            # 6. RETORNO PARA O FRONTEND
            return jsonify(resultado), 200

        except Exception as e:
            print(f"[ERRO CRÍTICO NO BACKEND]: {str(e)}")
            return jsonify({"msg": "Erro ao processar análise", "error": str(e)}), 500

        def preparar_dataframe(lista_objetos):
            """Função auxiliar interna para garantir a estrutura do DF"""
            if not lista_objetos:
                return pd.DataFrame(columns=['date', 'description', 'amount', 'description_normalized', 'category', 'type'])
            
            df = pd.DataFrame([t.__dict__ for t in lista_objetos]).drop(columns=['_sa_instance_state'], errors='ignore')
            
            # Mapeamento explícito e seguro
            mapeamento = {
                'date': 'date',
                'description': 'description',
                'value': 'amount', # O Analyzer usa 'amount'
                'entity': 'description_normalized',
                'category': 'category'
            }
            # Filtra apenas as colunas que realmente existem para renomear
            existentes = {k: v for k, v in mapeamento.items() if k in df.columns}
            df.rename(columns=existentes, inplace=True)
            
            # Criação do Type (Double Check)
            if 'amount' in df.columns:
                df['type'] = df['amount'].apply(lambda x: 'expense' if x < 0 else 'income')
                
            return df

        # Processa os dois períodos
        df_atual = preparar_dataframe(transacoes_atuais_db)
        df_anterior = preparar_dataframe(transacoes_anteriores_db)

        # Agora o Analyzer recebe um DF garantido
        analyzer = Analyzer()
        impacto_atual = analyzer.calculate_impact(df_atual)

        # ... (segue para o retorno do jsonify)
        

        # 6. Categorias Disponíveis para o Filtro do Frontend
        available_categories_from_db = []
        if not df_atual.empty:
            available_categories_from_db = list(df_atual['category'].dropna().unique())
        
        available_categories_set = set(DEFAULT_CATEGORIES)
        available_categories_set.update(available_categories_from_db)
        available_categories = sorted(list(available_categories_set))

        # 7. Sua Análise Comparativa Original
        # Nota: Passamos os DFs renomeados conforme sua função espera
        resultado_analise = analisar_fluxo_de_caixa_comparativo(
            df_atual.rename(columns={'amount': 'Valor', 'description_normalized': 'Entidade', 'category': 'Categoria', 'date': 'Data', 'description': 'Descrição'}), 
            df_anterior.rename(columns={'amount': 'Valor', 'description_normalized': 'Entidade', 'category': 'Categoria', 'date': 'Data', 'description': 'Descrição'}), 
            user_id=current_user_id, 
            app=app,
            period_name=period
        )
        print("--- [DEBUG] Dados prontos! Enviando para o front... ---")
        
        return jsonify({
            "analise": resultado_analise,
            "impacto": impacto_atual, # Dados novos do ranking percentual
            "availableCategories": available_categories 
        })


    @app.route('/salvar-regras', methods=['POST'])
    @jwt_required()
    def salvar_regras():
        current_user_id = get_jwt_identity()
        nova_regra = request.json
        if not nova_regra or 'entidade' not in nova_regra or 'categoria' not in nova_regra:
            return jsonify({"status": "erro", "mensagem": "Dados da regra inválidos"}), 400
        try:
            entidade = nova_regra['entidade']
            categoria = nova_regra['categoria']

            # 1. Salva ou atualiza a regra de categorização
            rule = CategorizationRule.query.filter_by(
                user_id=current_user_id, 
                entity_name=entidade
            ).first()
            
            if rule:
                rule.category = categoria
            else:
                rule = CategorizationRule(
                    entity_name=entidade,
                    category=categoria,
                    user_id=current_user_id
                )
                db.session.add(rule)
                
            # 2. RETROALIMENTAÇÃO DA IA: Aplica a nova regra imediatamente nas transações existentes
            transacoes_alvo = Transaction.query.filter_by(user_id=current_user_id, entity=entidade).all()
            for tx in transacoes_alvo:
                tx.category = categoria
                tx.confidence_level = "MANUAL_USER"
                tx.classification_rule = f"Classificado via regra manual do usuário para entidade: {entidade}"

            db.session.commit()
            return jsonify({"status": "sucesso", "mensagem": "Regra salva e transações atualizadas com sucesso!"})
            
        except Exception as e:
            db.session.rollback() 
            print(f"--- ERRO AO SALVAR REGRA: {e} ---")
            return jsonify({"status": "erro", "mensagem": "Falha ao salvar a regra no banco de dados."}), 500


    @app.route('/api/bulk-save-rules', methods=['POST'])
    @jwt_required()
    def bulk_save_rules():
        current_user_id = get_jwt_identity()
        data = request.get_json(silent=True) or {}
        rules = data.get('rules', [])
        if not rules:
            return jsonify({"msg": "Nenhuma regra para salvar."}), 400
        try:
            for rule_data in rules:
                entidade = rule_data.get('entidade')
                categoria = rule_data.get('categoria')
                if not entidade or not categoria:
                    continue 
                    
                # 1. Salva/Atualiza a regra
                regra_existente = CategorizationRule.query.filter_by(
                    user_id=current_user_id, 
                    entity_name=entidade
                ).first()
                
                if regra_existente:
                    regra_existente.category = categoria
                else:
                    nova_regra = CategorizationRule(
                        user_id=current_user_id,
                        entity_name=entidade,
                        category=categoria
                    )
                    db.session.add(nova_regra)
                    
                # 2. RETROALIMENTAÇÃO DA IA EM LOTE: Atualiza as transações no banco
                transacoes_alvo = Transaction.query.filter_by(user_id=current_user_id, entity=entidade).all()
                for tx in transacoes_alvo:
                    tx.category = categoria
                    tx.confidence_level = "MANUAL_USER"
                    tx.classification_rule = "Classificado via salvamento em lote de regras pelo usuário"

            db.session.commit()
            return jsonify({"msg": f"{len(rules)} regras salvas e transações sincronizadas com sucesso!"}), 200
            
        except Exception as e:
            db.session.rollback()
            print(f"--- ERRO AO SALVAR REGRAS EM LOTE: {e} ---")
            return jsonify({"msg": "Erro interno ao salvar regras e atualizar transações."}), 500

    @app.route('/api/generate-report', methods=['POST'])
    @jwt_required()
    def generate_report():
        # (Sem alterações)
        current_user_id = get_jwt_identity()
        data = request.get_json(silent=True) or {}
        period = data.get('period', 'this_month') 
        print(f"--- [IA Relatório] Gerando relatório para Usuário {current_user_id} no período {period} ---")

        today = date.today()
        end_date = today
        if period == 'this_month':
            start_date = today.replace(day=1)
        elif period == 'last_month':
            last_month_end = today.replace(day=1) - timedelta(days=1)
            start_date = last_month_end.replace(day=1)
            end_date = last_month_end
        elif period == 'last_90_days':
            start_date = today - timedelta(days=89)
        else: 
            start_date = today - timedelta(days=29)
        period_duration = end_date - start_date
        previous_end_date = start_date - timedelta(days=1)
        previous_start_date = previous_end_date - period_duration
        transacoes_atuais_db = Transaction.query.filter(Transaction.user_id == current_user_id, Transaction.date.between(start_date, end_date), Transaction.is_split == False).all()
        transacoes_anteriores_db = Transaction.query.filter(Transaction.user_id == current_user_id, Transaction.date.between(previous_start_date, previous_end_date), Transaction.is_split == False).all()
        df_atual = pd.DataFrame([t.__dict__ for t in transacoes_atuais_db]).drop(columns=['_sa_instance_state'], errors='ignore')
        df_anterior = pd.DataFrame([t.__dict__ for t in transacoes_anteriores_db]).drop(columns=['_sa_instance_state'], errors='ignore')
        for df in [df_atual, df_anterior]:
            if not df.empty:
                df.rename(columns={'date': 'Data', 'description': 'Descrição', 'value': 'Valor', 'entity': 'Entidade', 'category': 'Categoria'}, inplace=True)

        analise_completa = analisar_fluxo_de_caixa_comparativo(
            df_atual, 
            df_anterior, 
            user_id=current_user_id, 
            app=app, 
            period_name=period
        )
        if not transacoes_atuais_db:
            return jsonify({"msg": "Não há transações no período selecionado."}), 400
        if not gerar_sumario_ia:
            return jsonify({"msg": "Função de IA não está disponível."}), 500
        try:
            sumario_texto = gerar_sumario_ia(analise_completa)
            print(f"--- [IA Relatório] Relatório gerado com sucesso. ---")
            return jsonify({"report_text": sumario_texto})
        except Exception as e:
            print(f"--- [IA Relatório] ERRO: {e} ---")
            return jsonify({"msg": "Não foi possível gerar o relatório. Verifique a configuração do serviço de IA."}), 503

    @app.route('/api/category-types', methods=['GET'])
    @jwt_required()
    def get_category_types():
        # (Sem alterações)
        current_user_id = get_jwt_identity()
        try:
            tipos_salvos_db = CategoryType.query.filter_by(user_id=current_user_id).all()
            mapa_tipos_salvos = {tipo.category_name: tipo.type for tipo in tipos_salvos_db}
            categorias_unicas_query = db.session.query(Transaction.category)\
                .filter(Transaction.user_id == current_user_id, Transaction.category != None)\
                .distinct()
            categorias_unicas_db = [row[0] for row in categorias_unicas_query.all()]
            categorias_set = set(DEFAULT_CATEGORIES)
            categorias_set.update(categorias_unicas_db)
            categorias_unicas_totais = list(categorias_set)
            
            lista_final_tipos = []
            categorias_processadas = set() 
            for category_name in categorias_unicas_totais:
                if category_name not in categorias_processadas:
                    tipo_atribuido = mapa_tipos_salvos.get(category_name, 'NaoClassificado') 
                    lista_final_tipos.append({
                        "category_name": category_name,
                        "type": tipo_atribuido
                    })
                    categorias_processadas.add(category_name)
                
            for category_name, type in mapa_tipos_salvos.items():
                if category_name not in categorias_processadas:
                        lista_final_tipos.append({
                        "category_name": category_name,
                        "type": type
                    })
                        categorias_processadas.add(category_name)
            return jsonify(lista_final_tipos), 200
        except Exception as e:
            db.session.rollback()
            print(f"--- ERRO AO BUSCAR TIPOS DE CATEGORIA: {e} ---")
            print(traceback.format_exc())
            return jsonify({"erro": "Erro ao buscar tipos de categoria."}), 500

    @app.route('/api/save-category-types', methods=['POST'])
    @jwt_required()
    def save_category_types():
        # (Sem alterações)
        current_user_id = get_jwt_identity()
        data = request.get_json(silent=True) or {}
        if not data or not isinstance(data, list):
            return jsonify({"erro": "Formato de dados inválido. Esperava uma lista."}), 400
        try:
            tipos_existentes_db = CategoryType.query.filter_by(user_id=current_user_id).all()
            mapa_tipos_db = {tipo.category_name: tipo for tipo in tipos_existentes_db}
            tipos_para_adicionar = []
            count_atualizados = 0
            for item in data:
                category_name = item.get('category_name')
                new_type = item.get('type')
                if not category_name or not new_type:
                    continue 
                if new_type not in ['Receita', 'Custo Fixo', 'Custo Variável', 'Despesa Pessoal', 'NaoClassificado']:
                    continue 
                if category_name in mapa_tipos_db:
                    regra_existente = mapa_tipos_db[category_name]
                    if regra_existente.type != new_type:
                        regra_existente.type = new_type
                        count_atualizados += 1
                else:
                    nova_regra_tipo = CategoryType(
                        category_name=category_name,
                        type=new_type,
                        user_id=current_user_id
                    )
                    tipos_para_adicionar.append(nova_regra_tipo)
            if tipos_para_adicionar:
                db.session.add_all(tipos_para_adicionar)
            db.session.commit()
            msg = f"{len(tipos_para_adicionar)} novos tipos de categoria salvos e {count_atualizados} atualizados."
            print(f"--- [TIPOS DE CATEGORIA] {msg} para usuário {current_user_id} ---")
            return jsonify({"msg": msg}), 200
        except Exception as e:
            db.session.rollback()
            print(f"--- ERRO AO SALVAR TIPOS DE CATEGORIA: {e} ---")
            print(traceback.format_exc())
            return jsonify({"erro": "Erro interno ao salvar os tipos de categoria."}), 500

    @app.route('/api/metas', methods=['GET'])
    @jwt_required()
    def get_metas():
        # (Sem alterações)
        current_user_id = get_jwt_identity()
        period = request.args.get('period', 'this_month')
        try:
            metas_db = Meta.query.filter_by(
                user_id=current_user_id,
                period=period
            ).all()
            mapa_metas = {meta.kpi_name: meta.target_value for meta in metas_db}
            return jsonify(mapa_metas), 200
        except Exception as e:
            print(f"--- ERRO AO BUSCAR METAS: {e} ---")
            print(traceback.format_exc())
            return jsonify({"erro": "Erro ao buscar metas."}), 500

    @app.route('/api/metas', methods=['POST'])
    @jwt_required()
    def save_metas():
        # (Sem alterações)
        current_user_id = get_jwt_identity()
        data = request.get_json(silent=True) or {}
        period = data.get('period')
        metas_map = data.get('metas')
        if not period or not isinstance(metas_map, dict):
            return jsonify({"erro": "Formato de dados inválido."}), 400
        try:
            metas_existentes_db = Meta.query.filter_by(
                user_id=current_user_id,
                period=period
            ).all()
            mapa_metas_db = {meta.kpi_name: meta for meta in metas_existentes_db}
            novas_metas = []
            count_atualizados = 0
            for kpi_name, target_value in metas_map.items():
                try:
                    target_float = float(target_value)
                except (ValueError, TypeError):
                    continue 
                if kpi_name in mapa_metas_db:
                    meta_existente = mapa_metas_db[kpi_name]
                    if meta_existente.target_value != target_float:
                        meta_existente.target_value = target_float
                        count_atualizados += 1
                else:
                    nova_meta = Meta(
                        user_id=current_user_id,
                        period=period,
                        kpi_name=kpi_name,
                        target_value=target_float
                    )
                    novas_metas.append(nova_meta)
            if novas_metas:
                db.session.add_all(novas_metas)
            db.session.commit()
            msg = f"{len(novas_metas)} novas metas salvas e {count_atualizados} atualizadas."
            print(f"--- [METAS] {msg} para usuário {current_user_id} ---")
            return jsonify({"msg": msg}), 200
        except Exception as e:
            db.session.rollback()
            print(f"--- ERRO AO SALVAR METAS: {e} ---")
            print(traceback.format_exc())
            return jsonify({"erro": "Erro interno ao salvar as metas."}), 500
            

    @app.route('/api/orcamento', methods=['GET'])
    @jwt_required()
    def get_orcamento():
        """
        Busca os valores orçados (budget) salvos pelo usuário para um período.
        """
        current_user_id = get_jwt_identity()
        period = request.args.get('period', 'this_month')
        
        try:
            orcamentos_db = Orcamento.query.filter_by(
                user_id=current_user_id,
                period=period
            ).all()
            
            # Retorna um mapa (dict) de {item_name: budget_value}
            mapa_orcamento = {item.item_name: item.budget_value for item in orcamentos_db}
            
            return jsonify(mapa_orcamento), 200

        except Exception as e:
            print(f"--- ERRO AO BUSCAR ORÇAMENTO: {e} ---")
            print(traceback.format_exc())
            return jsonify({"erro": "Erro ao buscar orçamento."}), 500

    @app.route('/api/orcamento', methods=['POST'])
    @jwt_required()
    def save_orcamento():
        """
        Salva ou atualiza os valores orçados (budget) do usuário para um período.
        Recebe um objeto (mapa) de orçamentos.
        """
        current_user_id = get_jwt_identity()
        data = request.get_json(silent=True) or {}
        
        period = data.get('period')
        orcamento_map = data.get('orcamento') # Espera um { "receitaTotal": 10000, "Fornecedores": 5000 }

        if not period or not isinstance(orcamento_map, dict):
            return jsonify({"erro": "Formato de dados inválido."}), 400

        try:
            # 1. Busca todos os itens de orçamento existentes para este período
            orcamentos_existentes_db = Orcamento.query.filter_by(
                user_id=current_user_id,
                period=period
            ).all()
            mapa_orcamentos_db = {item.item_name: item for item in orcamentos_existentes_db}
            
            novos_itens = []
            count_atualizados = 0

            # 2. Itera no mapa recebido do frontend
            for item_name, budget_value in orcamento_map.items():
                
                try:
                    # Garante que o valor é um float
                    budget_float = float(budget_value)
                except (ValueError, TypeError):
                    continue # Pula se o valor não for um número (ex: string vazia)

                # Se o item já existe no DB, atualiza
                if item_name in mapa_orcamentos_db:
                    item_existente = mapa_orcamentos_db[item_name]
                    if item_existente.budget_value != budget_float:
                        item_existente.budget_value = budget_float
                        count_atualizados += 1
                # Se é um item novo, cria
                else:
                    novo_item = Orcamento(
                        user_id=current_user_id,
                        period=period,
                        item_name=item_name,
                        budget_value=budget_float
                    )
                    novos_itens.append(novo_item)

            if novos_itens:
                db.session.add_all(novos_itens)
                
            db.session.commit()
            
            msg = f"{len(novos_itens)} novos itens de orçamento salvos e {count_atualizados} atualizados."
            print(f"--- [ORÇAMENTO] {msg} para usuário {current_user_id} ---")
            return jsonify({"msg": msg}), 200

        except Exception as e:
            db.session.rollback()
            print(f"--- ERRO AO SALVAR ORÇAMENTO: {e} ---")
            print(traceback.format_exc())
            return jsonify({"erro": "Erro interno ao salvar o orçamento."}), 500
            
    #@app.route('/api/transaction/<int:tx_id>/split', methods=['POST'])
    @jwt_required()
    def split_transaction(tx_id):
        """
        Divide uma transação "pai" em múltiplas transações "filhas".
        Marca a "pai" como 'is_split = True' e cria as novas.
        """
        current_user_id = get_jwt_identity()
        data = request.get_json(silent=True) or {}
        
        # Espera: {'splits': [{'value': 1000, 'category': 'Custo Op', 'description': 'desc 1'}, {'value': 500, 'category': 'Pessoal', 'description': 'desc 2'}]}
        splits = data.get('splits') 

        if not splits or not isinstance(splits, list) or len(splits) < 2:
            return jsonify({"erro": "A divisão deve conter pelo menos duas novas transações."}), 400

        try:
            # 1. Encontra a transação "pai" (usando db.session.get para busca por PK)
            parent_tx = db.session.get(Transaction, tx_id)

            if not parent_tx or str(parent_tx.user_id) != current_user_id:
                return jsonify({"erro": "Transação original não encontrada."}), 404
            
            if parent_tx.is_split:
                return jsonify({"erro": "Esta transação já foi dividida."}), 400

            # 2. Valida os valores (compara floats usando 'math.isclose' para segurança)
            total_split_value = sum(float(s.get('value', 0)) for s in splits)
            
            if not math.isclose(abs(total_split_value), abs(parent_tx.value)):
                return jsonify({"erro": f"A soma das divisões (R$ {total_split_value:.2f}) não bate com o valor original (R$ {parent_tx.value:.2f})."}), 400

            # 3. Cria as transações "filhas"
            new_child_transactions = []
            for split_data in splits:
                if not split_data.get('category') or not split_data.get('value'):
                    raise ValueError("Cada divisão deve ter 'value' e 'category'.")
                
                # Garante que o valor da "filha" tenha o mesmo sinal da "pai"
                split_value = abs(float(split_data['value']))
                if parent_tx.value < 0:
                    split_value = -split_value

                child_tx = Transaction(
                    date=parent_tx.date,
                    description=split_data.get('description') or f"[DIVISÃO] {parent_tx.description}",
                    value=split_value,
                    entity=parent_tx.entity, # Herda a entidade da mãe
                    category=split_data['category'],
                    user_id=current_user_id,
                    parent_transaction_id=parent_tx.id # Link para a "mãe"
                )
                new_child_transactions.append(child_tx)

            # 4. Marca a "pai" como dividida
            parent_tx.is_split = True
            db.session.add(parent_tx)
            db.session.add_all(new_child_transactions)
            
            # 5. Comita a transação inteira (Tudo ou Nada)
            db.session.commit()
            
            print(f"--- [SPLIT] Transação {parent_tx.id} dividida em {len(new_child_transactions)} filhas para usuário {current_user_id} ---")
            return jsonify({"msg": "Transação dividida com sucesso!"}), 200

        except ValueError as ve:
            db.session.rollback()
            return jsonify({"erro": str(ve)}), 400
        except Exception as e:
            db.session.rollback()
            print(f"--- ERRO CRÍTICO AO DIVIDIR TRANSAÇÃO: {traceback.format_exc()} ---")
            return jsonify({"erro": "Erro interno ao salvar a divisão."}), 500
    # --- [FIM DA NOVA ROTA V5.5] ---
    # --- [NOVO NÍVEL 10] Rota para o Dossiê de Crédito ---
    @app.route('/api/dossie-data', methods=['GET'])
    @jwt_required()
    def get_dossie_data():
        """
        Coleta os KPIs dos últimos 6 meses para montar o Dossiê.
        Esta é uma rota "pesada" que roda a análise 6x.
        """
        current_user_id = get_jwt_identity()
        print(f"--- [DOSSIÊ N.10] Iniciando geração do Dossiê para Usuário {current_user_id} ---")
        
        try:
            historico_kpis = []
            today = date.today()
            
            # Loop pelos últimos 6 meses (de 5 meses atrás até o mês atual)
            for i in range(5, -1, -1): # Loop: 5, 4, 3, 2, 1, 0
                
                # 1. Calcula o período (ex: Mês Atual, Mês-1, Mês-2...)
                data_alvo = today - relativedelta(months=i)
                period_name = f"{data_alvo.year}-{data_alvo.month:02d}" # Ex: "2025-11"
                
                start_date = data_alvo.replace(day=1)
                end_date = (start_date + relativedelta(months=1)) - timedelta(days=1)
                
                # (Lógica de período anterior para 'change' - não essencial pro Dossiê, mas mantém a função)
                period_duration = end_date - start_date
                previous_end_date = start_date - timedelta(days=1)
                previous_start_date = previous_end_date - period_duration

                # 2. Busca os dados daquele mês (APENAS TRANSAÇÕES "LIMPAS")
                transacoes_atuais_db = Transaction.query.filter(
                    Transaction.user_id == current_user_id,
                    Transaction.date.between(start_date, end_date),
                    Transaction.is_split == False # <-- A MÁGICA DO N. 9.1
                ).all()
                
                transacoes_anteriores_db = Transaction.query.filter(
                    Transaction.user_id == current_user_id,
                    Transaction.date.between(previous_start_date, previous_end_date),
                    Transaction.is_split == False
                ).all()

                df_atual = pd.DataFrame([t.__dict__ for t in transacoes_atuais_db]).drop(columns=['_sa_instance_state'], errors='ignore')
                df_anterior = pd.DataFrame([t.__dict__ for t in transacoes_anteriores_db]).drop(columns=['_sa_instance_state'], errors='ignore')

                for df in [df_atual, df_anterior]:
                    if not df.empty:
                        df.rename(columns={'date': 'Data', 'description': 'Descrição', 'value': 'Valor', 'entity': 'Entidade', 'category': 'Categoria'}, inplace=True)
                
                # 3. Roda a análise COMPLETA para aquele mês
                # (Passamos o period_name como "this_month" p/ buscar as Metas/Orçamento corretas se houver)
                # (Idealmente, o period_name seria dinâmico, ex: "2025-11", mas simplificamos)
                analise_mensal = analisar_fluxo_de_caixa_comparativo(
                    df_atual, 
                    df_anterior, 
                    user_id=current_user_id, 
                    app=app,
                    period_name="this_month" # Simplificação: usa o orçamento/metas de "this_month" como base
                )
                
                # 4. Salva os KPIs e o nome do período
                analise_mensal['kpis']['period_name'] = period_name
                historico_kpis.append(analise_mensal['kpis'])

            # 5. Calcula o Score com base no histórico
            score_final = calcular_leadpym_score(historico_kpis)
            
            print(f"--- [DOSSIÊ N.10] Dossiê gerado. Score: {score_final.get('nota')} ---")
            
            return jsonify({
                "historico": historico_kpis,
                "score": score_final
            })

        except Exception as e:
            print(f"--- ERRO CRÍTICO AO GERAR DOSSIÊ: {traceback.format_exc()} ---")
            return jsonify({"erro": "Erro interno ao gerar o dossiê de crédito."}), 500
    # --- [FIM DO NÍVEL 10] ---
    @app.cli.command("create-db")
    def create_db():
        """Cria tabelas ausentes sem apagar dados existentes."""
        with app.app_context():
            print("💥 Verificando tabelas existentes...")
            # Dados existentes são preservados.
            
            print("🏗️ Criando novas tabelas com a estrutura de IA e Splits...")
            db.create_all()
            
            print("✅ Tabelas verificadas com sucesso!")

    return app

# --- 4. INICIALIZAÇÃO DO SERVIDOR ---
app = create_app()
