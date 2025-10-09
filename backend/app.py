from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import os
import json
import traceback
from ai_handler import get_column_mapping_from_ai
from parsers import parse_universal_extrato
from dotenv import load_dotenv

from o_script_universal import analisar_fluxo_de_caixa

load_dotenv()

app = Flask(__name__)
CORS(app)

@app.route('/upload', methods=['POST'])
def upload_extrato():
    if 'extrato' not in request.files:
        return jsonify({"erro": "Nenhum arquivo enviado"}), 400
    arquivo = request.files['extrato']
    # Não precisamos mais do 'tipo_planilha', a IA vai descobrir!
    saldo_inicial_str = request.form.get('saldo_inicial', '0')
    
    try:
        saldo_inicial = float(saldo_inicial_str.replace(',', '.'))
    except ValueError:
        saldo_inicial = 0.0

    if arquivo.filename == '':
        return jsonify({"erro": "Nome de arquivo vazio"}), 400

    caminho_temporario = os.path.join("temp", arquivo.filename)
    os.makedirs("temp", exist_ok=True)
    arquivo.save(caminho_temporario)
    
    try:
        # --- ETAPA 1: A "ESPIADA" NA PLANILHA ---
        # Lemos apenas as 10 primeiras linhas para ter uma amostra
        df_amostra = pd.read_excel(caminho_temporario, nrows=10)
        amostra_csv = df_amostra.to_csv(index=False)

        # --- ETAPA 2: PERGUNTAR À IA ---
        print("Enviando amostra para a IA para obter o mapeamento...")
        mapeamento_colunas = get_column_mapping_from_ai(amostra_csv)

        # Verificação de erro da IA
        if "erro" in mapeamento_colunas:
            return jsonify({"erro": f"A IA falhou em analisar a planilha: {mapeamento_colunas['erro']}"}), 500
        print(f"IA retornou o mapeamento: {mapeamento_colunas}")

        # --- ETAPA 3: USAR O PARSER UNIVERSAL ---
        # Agora processamos o arquivo inteiro usando o mapa da IA
        df_limpo, avisos = parse_universal_extrato(caminho_temporario, mapeamento_colunas)
        
        resultado_analise = None
        if df_limpo is not None and not df_limpo.empty:
            # A análise principal continua a mesma!
            resultado_analise = analisar_fluxo_de_caixa(df_limpo, saldo_inicial)
        
        # Juntamos os avisos do parser com qualquer outra informação
        resposta_final = { "analise": resultado_analise, "avisos": avisos }
        
        # Adiciona o mapeamento da IA nos avisos para debug (opcional, mas útil)
        resposta_final["avisos"].insert(0, f"IA identificou o layout: {mapeamento_colunas}")
        
        return jsonify(resposta_final)

    except Exception:
        tb_str = traceback.format_exc()
        print(f"--- ERRO DETALHADO NO BACKEND ---\n{tb_str}\n---------------------------------")
        return jsonify({"erro": "Ocorreu um erro crítico no servidor.", "traceback": tb_str}), 500
    finally:
        if os.path.exists(caminho_temporario):
            os.remove(caminho_temporario)


@app.route('/salvar-regras', methods=['POST'])
def salvar_regras():
    nova_regra = request.json
    if not nova_regra or 'entidade' not in nova_regra or 'categoria' not in nova_regra:
        return jsonify({"status": "erro", "mensagem": "Dados da regra inválidos"}), 400
    caminho_arquivo_regras = 'regras_de_categorizacao.json'
    try:
        regras = {}
        try:
            with open(caminho_arquivo_regras, 'r', encoding='utf-8') as f:
                regras = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        regras[nova_regra['entidade']] = nova_regra['categoria']
        with open(caminho_arquivo_regras, 'w', encoding='utf-8') as f:
            json.dump(regras, f, indent=4, ensure_ascii=False)
        return jsonify({"status": "sucesso", "mensagem": "Regra salva com sucesso!"})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": f"Falha ao salvar a regra: {e}"}), 500

if __name__ == '__main__':
    app.run(debug=True)