import os
import pandas as pd
import traceback
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from sqlalchemy.exc import IntegrityError

from models import User, CategorizationRule, Transaction, CategoryType
from ai_handler import get_column_mapping_from_ai, gerar_sumario_ia
from parsers import parse_universal_extrato, extrair_entidade_v4, extrair_entidade_hibrida, _detectar_mapeamento_automatico
from o_script_universal import analisar_fluxo_de_caixa_comparativo
from datetime import datetime, date, timedelta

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
        origins="*", # Permite o seu frontend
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
            if not arquivos or (len(arquivos) == 1 and arquivos[0].filename == ''): 
                return jsonify({"erro": "Nenhum arquivo enviado"}), 400
                
            os.makedirs("temp", exist_ok=True)
            lista_de_dataframes, avisos_consolidados, caminhos_temporarios = [], [], []
            
            for i, arquivo in enumerate(arquivos):
                caminho_temporario = os.path.join("temp", f"{current_user_id}_{i}_{arquivo.filename}")
                arquivo.save(caminho_temporario)
                caminhos_temporarios.append(caminho_temporario)
                
                # --- [INÍCIO DA LÓGICA ATUALIZADA] ---
                # Nós removemos a chamada para get_column_mapping_from_ai
                # e usamos nosso _detectar_mapeamento_automatico
                # ---
                
                MODO_DEV = os.getenv('MODO_DEV', 'False').lower() == 'true'
                mapeamento_colunas = None
                avisos_mapa = []

                if MODO_DEV:
                    print("--- [UPLOAD] Rodando em MODO_DEV com mapa fixo. ---")
                    mapeamento_colunas = { 
                        "data": "Data", 
                        "descricao": "Lançamento", 
                        "valor": "Valor", 
                        "categoria": "Categoria", 
                        "tipo_valor": "unico" 
                    }
                else:
                    print(f"--- [UPLOAD] Rodando em MODO_PROD. Usando detetive de colunas... ---")
                    # Substitui a IA pelo detetive local
                    mapeamento_colunas, avisos_mapa = _detectar_mapeamento_automatico(caminho_temporario)
                    
                    if avisos_mapa:
                        avisos_consolidados.extend(avisos_mapa) # Adiciona avisos do detetive

                # Verificação de falha (se o detetive retornou None)
                if not mapeamento_colunas:
                    avisos_consolidados.append(f"Falha ao processar '{arquivo.filename}': Não foi possível detectar as colunas essenciais.")
                    continue # Pula para o próximo arquivo
                    
                # --- [FIM DA LÓGICA ATUALIZADA] ---

                # O resto da sua lógica continua exatamente igual
                
                df_limpo, avisos_parse = parse_universal_extrato(caminho_temporario, mapeamento_colunas)
                avisos_consolidados.extend(avisos_parse)
                
                if df_limpo is not None and not df_limpo.empty: 
                    lista_de_dataframes.append(df_limpo)
            
            if not lista_de_dataframes: 
                return jsonify({"erro": "Nenhum dos arquivos pôde ser processado.", "avisos": avisos_consolidados}), 400
                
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
            # (Sua lógica de sincronização continua aqui, sem alterações)
            # ====================================================================
            print(f"--- [SYNC RULES] Iniciando sincronização da tabela de regras...")
            entidades_genericas_para_ignorar = ['Desconhecido', 'Descrição Ausente', 'Pix Recebido', 'Pix Enviado']
            df_pares_validos = df_consolidado.dropna(subset=['Categoria'])
            df_pares_validos = df_pares_validos[~df_pares_validos['Entidade'].isin(entidades_genericas_para_ignorar)]
            pares_unicos_df = df_pares_validos[['Entidade', 'Categoria']].drop_duplicates()
            regras_existentes_db = CategorizationRule.query.filter_by(user_id=current_user_id).all()
            mapa_regras_db = {regra.entity_name: regra for regra in regras_existentes_db}
            regras_para_adicionar_na_sessao = []
            regras_atualizadas_count = 0
            for _, row in pares_unicos_df.iterrows():
                entidade = row['Entidade']
                categoria = row['Categoria']
                if entidade in mapa_regras_db:
                    regra_existente = mapa_regras_db[entidade] 
                    if regra_existente.category != categoria:
                        regra_existente.category = categoria
                        regras_atualizadas_count += 1
                else:
                    nova_regra = CategorizationRule(
                        user_id=current_user_id,
                        entity_name=entidade,
                        category=categoria
                    )
                    regras_para_adicionar_na_sessao.append(nova_regra)
                    mapa_regras_db[entidade] = nova_regra
            if regras_para_adicionar_na_sessao:
                db.session.add_all(regras_para_adicionar_na_sessao)
            if regras_atualizadas_count > 0:
                print(f"--- [SYNC RULES] {regras_atualizadas_count} regras existentes atualizadas na sessão.")
            # --- FIM DA CIRURGIA DE SINCRONIZAÇÃO ---
            # ====================================================================

            # ====================================================================
            # --- A NOVA LÓGICA OTIMIZADA: MÉTODO "CARRETA" ---
            # (Sua lógica da "Carreta" continua aqui, sem alterações)
            # ====================================================================
            existing_transactions = db.session.query(Transaction.date, Transaction.description, Transaction.value).filter_by(user_id=current_user_id).all()
            existing_transactions_set = set(existing_transactions)
            new_transactions_to_add = []
            for index, row in df_consolidado.iterrows():
                transaction_tuple = (row['Data'].date(), row['Descrição'], row['Valor'])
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
                    existing_transactions_set.add(transaction_tuple)

            if new_transactions_to_add:
                db.session.add_all(new_transactions_to_add)
                db.session.commit() # Salva transações E regras sincronizadas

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
    @app.route('/api/category-types', methods=['GET'])
    @jwt_required()
    def get_category_types():
        """
        Busca todas as categorias únicas do usuário e seus tipos (Fixo, Variável)
        para preencher a página de configuração.
        """
        current_user_id = get_jwt_identity()
        
        try:
            # 1. Busca todos os tipos que o usuário JÁ salvou no DB
            tipos_salvos_db = CategoryType.query.filter_by(user_id=current_user_id).all()
            mapa_tipos_salvos = {tipo.category_name: tipo.type for tipo in tipos_salvos_db}

            # 2. Busca todas as categorias ÚNICAS que o usuário tem nas Transações
            #    (Isso garante que novas categorias do upload apareçam na lista)
            categorias_unicas_query = db.session.query(Transaction.category)\
                .filter(Transaction.user_id == current_user_id, Transaction.category != None)\
                .distinct()
                
            categorias_unicas = [row[0] for row in categorias_unicas_query.all()]
            
            # 3. Combina as duas listas
            lista_final_tipos = []
            categorias_processadas = set() # Para evitar duplicatas

            # Adiciona categorias das transações
            for category_name in categorias_unicas:
                if category_name not in categorias_processadas:
                    # O 'NaoClassificado' força o usuário a escolher
                    tipo_atribuido = mapa_tipos_salvos.get(category_name, 'NaoClassificado') 
                    lista_final_tipos.append({
                        "category_name": category_name,
                        "type": tipo_atribuido
                    })
                    categorias_processadas.add(category_name)
                
            # Adiciona categorias que estão salvas mas ainda não têm transações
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
        """
        Salva (ou atualiza) os tipos de categoria (Fixo, Variável, Receita)
        para um usuário. Recebe uma lista de objetos.
        """
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data or not isinstance(data, list):
            return jsonify({"erro": "Formato de dados inválido. Esperava uma lista."}), 400

        try:
            # 1. Busca todos os tipos existentes para este usuário
            tipos_existentes_db = CategoryType.query.filter_by(user_id=current_user_id).all()
            mapa_tipos_db = {tipo.category_name: tipo for tipo in tipos_existentes_db}
            
            tipos_para_adicionar = []
            count_atualizados = 0

            # 2. Itera sobre a lista recebida do frontend
            for item in data:
                category_name = item.get('category_name')
                new_type = item.get('type')

                if not category_name or not new_type:
                    continue # Pula item malformado
                    
                if new_type not in ['Receita', 'Custo Fixo', 'Custo Variável', 'NaoClassificado']:
                    continue # Pula tipo inválido

                # Se a categoria já existe no DB, atualiza o tipo
                if category_name in mapa_tipos_db:
                    regra_existente = mapa_tipos_db[category_name]
                    if regra_existente.type != new_type:
                        regra_existente.type = new_type
                        count_atualizados += 1
                # Se é uma nova categoria, cria um novo objeto
                else:
                    nova_regra_tipo = CategoryType(
                        category_name=category_name,
                        type=new_type,
                        user_id=current_user_id
                    )
                    tipos_para_adicionar.append(nova_regra_tipo)

            # 3. Adiciona os novos de uma vez
            if tipos_para_adicionar:
                db.session.add_all(tipos_para_adicionar)
                
            # 4. Salva tudo (novos e atualizados)
            db.session.commit()
            
            msg = f"{len(tipos_para_adicionar)} novos tipos de categoria salvos e {count_atualizados} atualizados."
            print(f"--- [TIPOS DE CATEGORIA] {msg} para usuário {current_user_id} ---")
            return jsonify({"msg": msg}), 200

        except Exception as e:
            db.session.rollback()
            print(f"--- ERRO AO SALVAR TIPOS DE CATEGORIA: {e} ---")
            print(traceback.format_exc())
            return jsonify({"erro": "Erro interno ao salvar os tipos de categoria."}), 500

    @app.cli.command("create-db")
    def create_db():
        with app.app_context():
            db.create_all()
        print("Banco de dados inicializado!")
        
    return app

# --- 4. INICIALIZAÇÃO DO SERVIDOR ---
app = create_app()
