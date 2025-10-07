from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import os
import json
import traceback


from parsers import parse_extrato_banco_do_brasil_pf, parse_extrato_sorveteria
from o_script_universal import analisar_fluxo_de_caixa

app = Flask(__name__)
CORS(app)

@app.route('/upload', methods=['POST'])
def upload_extrato():
    if 'extrato' not in request.files:
        return jsonify({"erro": "Nenhum arquivo enviado"}), 400
    arquivo = request.files['extrato']
    tipo_planilha = request.form.get('tipo_planilha')
    saldo_inicial_str = request.form.get('saldo_inicial', '0')
    
    try:
        # Permite vírgula como separador decimal
        saldo_inicial = float(saldo_inicial_str.replace(',', '.'))
    except ValueError:
        saldo_inicial = 0.0

    if arquivo.filename == '':
        return jsonify({"erro": "Nome de arquivo vazio"}), 400

    caminho_temporario = os.path.join("temp", arquivo.filename)
    os.makedirs("temp", exist_ok=True)
    arquivo.save(caminho_temporario)
    
    try:
        df_limpo, avisos = None, []
        if tipo_planilha == 'sorveteria':
            df_limpo, avisos = parse_extrato_sorveteria(caminho_temporario)
        else:
            # Mantemos a opção do BB, mas o foco é na sorveteria
            df_limpo, avisos = parse_extrato_banco_do_brasil_pf(caminho_temporario)

        resultado_analise = None
        if df_limpo is not None and not df_limpo.empty:
            resultado_analise = analisar_fluxo_de_caixa(df_limpo, saldo_inicial)
        
        return jsonify({ "analise": resultado_analise, "avisos": avisos })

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