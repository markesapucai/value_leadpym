import os
import pandas as pd
import traceback
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from sqlalchemy.exc import IntegrityError

from models import User, CategorizationRule, Product, Transaction
from ai_handler import get_column_mapping_from_ai, gerar_sumario_ia
from parsers import parse_universal_extrato, extrair_entidade_v4, extrair_entidade_hibrida
from o_script_universal import analisar_fluxo_de_caixa_comparativo
from datetime import datetime, date, timedelta
from sqlalchemy import not_

# Nossas novas importações para o sistema V3
from extensions import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, JWTManager
from datetime import datetime, date
from dateutil.relativedelta import relativedelta

from o_script_universal import analisar_fluxo_de_caixa
# Carrega as variáveis de ambiente (do arquivo .env)
load_dotenv()

def create_app():
    app = Flask(__name__)
    CORS(app, 
        origins=["http://localhost:5173", "https://value-leadpym.vercel.app"], # Permite o seu frontend
        methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"], # Permite os métodos necessários
        allow_headers=["Authorization", "Content-Type"], # Permite os cabeçalhos de JWT e JSON
        supports_credentials=True # Permite o envio de cookies/tokens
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
        if not current_user_id:
            return jsonify({"erro": "Usuário não identificado"}), 401

        try:
            arquivos = request.files.getlist('extratos[]')
            if not arquivos or (len(arquivos) == 1 and arquivos[0].filename == ''): return jsonify({"erro": "Nenhum arquivo enviado"}), 400
            os.makedirs("temp", exist_ok=True)
            lista_de_dataframes, avisos_consolidados, caminhos_temporarios = [], [], []
            for i, arquivo in enumerate(arquivos):
                caminho_temporario = os.path.join("temp", f"{current_user_id}_{i}_{arquivo.filename}")
                arquivo.save(caminho_temporario)
                caminhos_temporarios.append(caminho_temporario)
                MODO_DEV = os.getenv('MODO_DEV', 'False').lower() == 'true'
                if MODO_DEV: mapeamento_colunas = { "data": "Data", "descricao": "Lançamento", "valor": "Valor", "categoria": "Categoria", "tipo_valor": "unico" }
                else:
                    df_amostra = pd.read_excel(caminho_temporario, nrows=10, dtype=str) if arquivo.filename.lower().endswith('.xlsx') else pd.read_csv(caminho_temporario, nrows=10, dtype=str, sep=None, engine='python')
                    mapeamento_colunas = get_column_mapping_from_ai(df_amostra.to_csv(index=False))
                if "erro" in mapeamento_colunas:
                    avisos_consolidados.append(f"Falha ao processar '{arquivo.filename}': {mapeamento_colunas.get('erro', 'IA não conseguiu ler')}")
                    continue
                df_limpo, avisos_parse = parse_universal_extrato(caminho_temporario, mapeamento_colunas)
                avisos_consolidados.extend(avisos_parse)
                if df_limpo is not None and not df_limpo.empty: lista_de_dataframes.append(df_limpo)
            if not lista_de_dataframes: return jsonify({"erro": "Nenhum dos arquivos pôde ser processado.", "avisos": avisos_consolidados}), 400
            df_consolidado = pd.concat(lista_de_dataframes, ignore_index=True).sort_values(by='Data').reset_index(drop=True)


            # 2. Enriquecimento dos dados (esta parte continua igual)
            regras_do_usuario = CategorizationRule.query.filter_by(user_id=current_user_id).all()
            regras_map = {regra.entity_name: regra.category for regra in regras_do_usuario}
            df_consolidado['Entidade'] = df_consolidado.apply(extrair_entidade_hibrida, axis=1)
            
            def aplicar_regras_se_necessario(row):
                if 'Categoria' in row and pd.notna(row['Categoria']):
                    return row['Categoria']
                return regras_map.get(row['Entidade']) 

            df_consolidado['Categoria'] = df_consolidado.apply(aplicar_regras_se_necessario, axis=1)

            # ====================================================================
            # --- INÍCIO DA CIRURGIA DE SINCRONIZAÇÃO DE REGRAS ---
            # (A correção para o Bug da Página de Configuração)
            # ====================================================================
            print(f"--- [SYNC RULES] Iniciando sincronização da tabela de regras...")
            
            # 1. Pega os pares únicos (Entidade, Categoria) do DataFrame JÁ PROCESSADO
            #    Isso reflete a "verdade" da planilha + regras antigas
            #    Nós filtramos 'Entidade' genérica para não poluir a tabela de regras
            entidades_genericas_para_ignorar = ['Desconhecido', 'Descrição Ausente', 'Pix Recebido', 'Pix Enviado']
            df_pares_validos = df_consolidado.dropna(subset=['Categoria'])
            df_pares_validos = df_pares_validos[~df_pares_validos['Entidade'].isin(entidades_genericas_para_ignorar)]
            pares_unicos_df = df_pares_validos[['Entidade', 'Categoria']].drop_duplicates()

            # 2. Pega todas as regras JÁ EXISTENTES no banco (em formato de objeto)
            #    (Nós já buscamos 'regras_do_usuario' antes, mas buscamos de novo
            #     para ter os objetos e poder atualizá-los)
            regras_existentes_db = CategorizationRule.query.filter_by(user_id=current_user_id).all()
            mapa_regras_db = {regra.entity_name: regra for regra in regras_existentes_db}
            
            regras_para_adicionar_na_sessao = []
            regras_atualizadas_count = 0

            # 3. Itera sobre os pares únicos do DataFrame e compara com o DB
            for _, row in pares_unicos_df.iterrows():
                entidade = row['Entidade']
                categoria = row['Categoria']
                
                if entidade in mapa_regras_db:
                    # BLOCO 1: REGRA JÁ EXISTE NO DB
                    regra_existente = mapa_regras_db[entidade] # Variável é criada
                    
                    # A checagem agora é DENTRO deste bloco
                    if regra_existente.category != categoria:
                        regra_existente.category = categoria
                        regras_atualizadas_count += 1
                        
                else:
                    # BLOCO 2: REGRA É NOVA
                    nova_regra = CategorizationRule(
                        user_id=current_user_id,
                        entity_name=entidade,
                        category=categoria
                    )
                    regras_para_adicionar_na_sessao.append(nova_regra)
                    # Adiciona no mapa em memória para não duplicar se aparecer de novo
                    mapa_regras_db[entidade] = nova_regra

            # 4. Adiciona as novas regras à sessão
            if regras_para_adicionar_na_sessao:
                db.session.add_all(regras_para_adicionar_na_sessao)
                
            
            if regras_atualizadas_count > 0:
                print(f"--- [SYNC RULES] {regras_atualizadas_count} regras existentes atualizadas na sessão.")
            
            # O 'db.session.commit()' que vem depois (no método CARRETA)
            # vai salvar TANTO as novas transações QUANTO as novas/atualizadas regras.
            # --- FIM DA CIRURGIA DE SINCRONIZAÇÃO ---
            # ====================================================================

            # ====================================================================
            # --- A NOVA LÓGICA OTIMIZADA: MÉTODO "CARRETA" ---
            # ====================================================================

            # Passo A: Consultar o banco de dados UMA ÚNICA VEZ para buscar transações existentes.
            # Criamos um "carimbo" único para cada transação (data, descrição, valor)
            existing_transactions = db.session.query(Transaction.date, Transaction.description, Transaction.value).filter_by(user_id=current_user_id).all()
            existing_transactions_set = set(existing_transactions)

            # Passo B: Preparar a "carga" da carreta, adicionando apenas o que for novo.
            new_transactions_to_add = []
            for index, row in df_consolidado.iterrows():
                # Cria o mesmo "carimbo" para a transação da planilha
                transaction_tuple = (row['Data'].date(), row['Descrição'], row['Valor'])
                
                # Se o carimbo NÃO ESTIVER no nosso set de transações existentes, é uma nova transação.
                if transaction_tuple not in existing_transactions_set:
                    nova_transacao = Transaction(
                        date=row['Data'].date(),
                        description=row['Descrição'],
                        value=row['Valor'],
                        entity=row['Entidade'],
                        category=row.get('Categoria'),
                        user_id=current_user_id
                    )
                    new_transactions_to_add.append(nova_transacao)
                    # Adiciona o carimbo ao set para evitar duplicatas dentro do mesmo arquivo
                    existing_transactions_set.add(transaction_tuple)

            # Passo C: Fazer a entrega em massa (se houver algo para entregar).
            if new_transactions_to_add:
                db.session.add_all(new_transactions_to_add) # Muito mais rápido que 'add' individual
                db.session.commit() # UMA ÚNICA VIAGEM!

            novas_transacoes_salvas = len(new_transactions_to_add)
            print(f"--- [UPLOAD V3.1 OTIMIZADO] {novas_transacoes_salvas} novas transações salvas para o usuário {current_user_id} ---")

            return jsonify({
                "msg": f"Upload bem-sucedido! {novas_transacoes_salvas} novas transações foram adicionadas ao seu histórico.",
                "avisos": avisos_consolidados
            }), 200

        except Exception as e:
            db.session.rollback()
            print(f"--- ERRO CRÍTICO NA ROTA UPLOAD: {traceback.format_exc()} ---")
            return jsonify({"erro": "Erro crítico no servidor durante o processamento do upload."}), 500
        finally:
            for caminho in caminhos_temporarios:
                if os.path.exists(caminho):
                    os.remove(caminho)

    @app.route('/api/dashboard-data', methods=['GET'])
    @jwt_required()
    def get_dashboard_data():
        current_user_id = get_jwt_identity()
        period = request.args.get('period', 'this_month')
        # --- A MUDANÇA CRUCIAL 1: Capturando o novo filtro de categoria ---
        category_filter = request.args.get('category', None)

        # --- Sua lógica de cálculo de datas (PERFEITA, INTOCADA) ---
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
        else: # Padrão para 'last_30_days'
            start_date = today - timedelta(days=29)

            # --- Seu cálculo de período anterior (PERFEITO, INTOCADO) ---
        period_duration = end_date - start_date
        previous_end_date = start_date - timedelta(days=1)
        previous_start_date = previous_end_date - period_duration
        
        print(f"--- [DASHBOARD V3] Buscando dados para Usuário {current_user_id} ---")
        print(f"--- [DASHBOARD V3] Período: {start_date} a {end_date} | Filtro: {category_filter} ---")

        # --- A MUDANÇA CRUCIAL 2: Aplicando o filtro na consulta ao banco ---
        # Primeiro, construímos a query base para o período ATUAL
        query_atual = Transaction.query.filter(
            Transaction.user_id == current_user_id,
            Transaction.date.between(start_date, end_date)
        )

        # Se um filtro de categoria foi enviado, adicionamos ele à query
        if category_filter and category_filter != 'all':
            query_atual = query_atual.filter(Transaction.category == category_filter)

        # Agora executamos a query final
        transacoes_atuais_db = query_atual.all()
        
        # A busca do período ANTERIOR continua a mesma, sem filtro!
        transacoes_anteriores_db = Transaction.query.filter(Transaction.user_id == current_user_id, Transaction.date.between(previous_start_date, previous_end_date)).all()

        # --- Sua lógica de conversão para DataFrame (PERFEITA, INTOCADA) ---
        df_atual = pd.DataFrame([t.__dict__ for t in transacoes_atuais_db]).drop(columns=['_sa_instance_state'], errors='ignore')
        df_anterior = pd.DataFrame([t.__dict__ for t in transacoes_anteriores_db]).drop(columns=['_sa_instance_state'], errors='ignore')
        
        # --- A MUDANÇA CRUCIAL 3: Informar ao frontend quais categorias estão disponíveis ---
        available_categories = []
        if not df_atual.empty and 'category' in df_atual.columns:
            # Pega todas as categorias do período atual, remove nulos, e cria uma lista única e ordenada
            available_categories = sorted(list(df_atual['category'].dropna().unique()))

        # Renomeia as colunas para o padrão que a análise espera (INTOCADO)
        for df in [df_atual, df_anterior]:
            if not df.empty:
                df.rename(columns={'date': 'Data', 'description': 'Descrição', 'value': 'Valor', 'entity': 'Entidade', 'category': 'Categoria'}, inplace=True)

        # --- Sua chamada para a análise comparativa (PERFEITA, INTOCADA) ---
        resultado_analise = analisar_fluxo_de_caixa_comparativo(df_atual, df_anterior, user_id=current_user_id, app=app)
        
        # Adicionamos a lista de categorias disponíveis à resposta final
        return jsonify({
            "analise": resultado_analise,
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


    @app.route('/api/products-config', methods=['GET'])
    @jwt_required()
    def get_products_config():
        current_user_id = get_jwt_identity()
        
        products_query = Product.query.filter_by(user_id=current_user_id)
        products_pendentes = products_query.filter(not_(Product.cost_rules.any())).all()
        
        
        # 1. Definimos a "LISTA BRANCA" de categorias que representam Custo Variável (COGS)
        #    Isso é o coração da sua lógica de consultoria.
        CATEGORIAS_DE_CUSTO_VARIAVEL = ['Fornecedores', 'Operacional'] 
        # (No futuro, você pode deixar o usuário editar esta lista!)
        
        # 2. Buscamos todas as regras do usuário
        query = CategorizationRule.query.filter_by(user_id=current_user_id)
        
        # 3. Filtramos para INCLUIR (com '.in_') APENAS as regras cujas
        #    categorias estão na nossa "lista branca".
        query = query.filter(CategorizationRule.category.in_(CATEGORIAS_DE_CUSTO_VARIAVEL))
        
        # 4. Ordenamos e executamos
        rules = query.order_by(CategorizationRule.entity_name).all() 
        

        # Formata os dados para o frontend (Isso está correto)
        products_data = []
        for p in products_pendentes:
            products_data.append({
                "id": p.id,
                "name": p.name,
                "cost_rules": [{"id": r.id, "name": r.entity_name} for r in p.cost_rules]
            })
            
        # Esta lista agora está FILTRADA e CORRETA (apenas custos variáveis)
        available_rules_data = [{"id": r.id, "name": r.entity_name} for r in rules]

        return jsonify({
            "products": products_data,
            "available_cost_entities": available_rules_data # <-- Agora envia a lista 100% limpa
        })

    # --- NOVA ROTA PARA SALVAR AS ASSOCIAÇÕES DE CUSTO ---
    @app.route('/api/products/<int:product_id>/associate-rules', methods=['POST'])
    @jwt_required()
    def associate_rules_to_product(product_id):
        current_user_id = get_jwt_identity()
        data = request.get_json()
        rule_ids = data.get('rule_ids', []) # <-- Espera 'rule_ids' do frontend

        product = Product.query.filter_by(id=product_id, user_id=current_user_id).first()
        if not product:
            return jsonify({"msg": "Produto não encontrado ou não pertence a este usuário"}), 404

        # Busca os objetos Rule correspondentes aos IDs recebidos
        rules = CategorizationRule.query.filter(CategorizationRule.id.in_(rule_ids), CategorizationRule.user_id==current_user_id).all()

        # A mágica do SQLAlchemy: apenas atribuímos a lista de objetos
        product.cost_rules = rules

        db.session.commit()

        print(f"--- [ASSOCIAÇÃO] Produto {product.id} associado a {len(rules)} regras de custo pelo usuário {current_user_id} ---")

        return jsonify({"msg": f"Associações para o produto '{product.name}' salvas com sucesso!"})

    @app.route('/api/bulk-save-rules', methods=['POST'])
    @jwt_required()
    def bulk_save_rules():
        current_user_id = get_jwt_identity()
        data = request.get_json()
        rules = data.get('rules', [])

        if not rules:
            return jsonify({"msg": "Nenhuma regra para salvar."}), 400

        try:
            for rule_data in rules:
                entidade = rule_data.get('entidade')
                categoria = rule_data.get('categoria')

                if not entidade or not categoria:
                    continue # Pula regras malformadas

                # Procura se já existe uma regra para essa entidade
                regra_existente = CategorizationRule.query.filter_by(
                    user_id=current_user_id, 
                    entity_name=entidade
                ).first()

                if regra_existente:
                    regra_existente.category = categoria # Atualiza a categoria
                else:
                    nova_regra = CategorizationRule(
                        user_id=current_user_id,
                        entity_name=entidade,
                        category=categoria
                    )
                    db.session.add(nova_regra)
            
            db.session.commit() # Salva TODAS as alterações de uma vez
            return jsonify({"msg": f"{len(rules)} regras salvas/atualizadas com sucesso!"}), 200

        except Exception as e:
            db.session.rollback()
            print(f"--- ERRO AO SALVAR REGRAS EM LOTE: {e} ---")
            return jsonify({"msg": "Erro interno ao salvar regras."}), 500

    @app.route('/api/generate-report', methods=['POST'])
    @jwt_required()
    def generate_report():
        current_user_id = get_jwt_identity()
        data = request.get_json()
        period = data.get('period', 'this_month') # Pega o período do frontend
        
        print(f"--- [IA Relatório] Gerando relatório para Usuário {current_user_id} no período {period} ---")

        # --- 1. Buscar os dados LIMPOS (exatamente como o /dashboard-data faz) ---
        # (Esta lógica é copiada da sua rota get_dashboard_data)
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
        else: # Padrão para 'last_30_days'
            start_date = today - timedelta(days=29)

        period_duration = end_date - start_date
        previous_end_date = start_date - timedelta(days=1)
        previous_start_date = previous_end_date - period_duration

        # Busca os dados JÁ LIMPOS (pois o usuário já salvou as regras)
        transacoes_atuais_db = Transaction.query.filter(Transaction.user_id == current_user_id, Transaction.date.between(start_date, end_date)).all()
        transacoes_anteriores_db = Transaction.query.filter(Transaction.user_id == current_user_id, Transaction.date.between(previous_start_date, previous_end_date)).all()

        df_atual = pd.DataFrame([t.__dict__ for t in transacoes_atuais_db]).drop(columns=['_sa_instance_state'], errors='ignore')
        df_anterior = pd.DataFrame([t.__dict__ for t in transacoes_anteriores_db]).drop(columns=['_sa_instance_state'], errors='ignore')
        
        for df in [df_atual, df_anterior]:
            if not df.empty:
                df.rename(columns={'date': 'Data', 'description': 'Descrição', 'value': 'Valor', 'entity': 'Entidade', 'category': 'Categoria'}, inplace=True)

        # --- 2. Rodar a análise completa ---
        # (Aqui garantimos que 'transacoesNaoCategorizadas' estará VAZIO, pois os dados estão limpos)
        analise_completa = analisar_fluxo_de_caixa_comparativo(df_atual, df_anterior, user_id=current_user_id, app=app)
        
        # --- 3. Chamar a IA com os dados LIMPOS ---
        if not gerar_sumario_ia:
            return jsonify({"msg": "Função de IA não está disponível."}), 500
            
        try:
            sumario_texto = gerar_sumario_ia(analise_completa)
            print(f"--- [IA Relatório] Relatório gerado com sucesso. ---")
            
            # --- 4. Retornar o TEXTO (o "txt" MVP que você pediu) ---
            return jsonify({"report_text": sumario_texto})
            
        except Exception as e:
            print(f"--- [IA Relatório] ERRO: {e} ---")
            return jsonify({"msg": f"Erro ao gerar relatório da IA: {e}"}), 500

    @app.cli.command("create-db")
    def create_db():
        with app.app_context():
            db.create_all()
        print("Banco de dados inicializado!")
        
    return app

# --- 4. INICIALIZAÇÃO DO SERVIDOR ---
app = create_app()
