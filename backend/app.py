# app.py - VERSÃO 100% COMPLETA E CORRIGIDA
from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import os
import json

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

    if arquivo.filename == '':
        return jsonify({"erro": "Nome de arquivo vazio"}), 400

    caminho_temporario = os.path.join("temp", arquivo.filename)
    os.makedirs("temp", exist_ok=True)
    arquivo.save(caminho_temporario)
    
    try:
        df_limpo, avisos = None, []
        if tipo_planilha == 'bb_pf':
            df_limpo, avisos = parse_extrato_banco_do_brasil_pf(caminho_temporario)
        elif tipo_planilha == 'sorveteria':
            df_limpo, avisos = parse_extrato_sorveteria(caminho_temporario)
        else:
            avisos = ["Erro: Tipo de planilha desconhecido."]

        resultado_analise = None
        # PEQUENA CORREÇÃO EXTRA AQUI: a sintaxe 'is not in' estava incorreta.
        if df_limpo is not None and not df_limpo.empty:
            resultado_analise = analisar_fluxo_de_caixa(df_limpo)
        
        return jsonify({ "analise": resultado_analise, "avisos": avisos })

    except Exception as e:
        print(f"ERRO NO BACKEND AO PROCESSAR UPLOAD: {e}")
        return jsonify({"erro": f"Falha no processamento do backend: {str(e)}"}), 500
    finally:
        if os.path.exists(caminho_temporario):
            os.remove(caminho_temporario)

# --- ROTA /salvar-regras CORRIGIDA E FINAL ---
@app.route('/salvar-regras', methods=['POST'])
def salvar_regras():
    nova_regra = request.json
    if not nova_regra or 'entidade' not in nova_regra or 'categoria' not in nova_regra:
        return jsonify({"status": "erro", "mensagem": "Dados da regra inválidos"}), 400

    caminho_arquivo_regras = 'regras_de_categorizacao.json'
    
    try:
        # Passo 1: Carregar regras existentes de forma segura.
        regras = {}
        try:
            with open(caminho_arquivo_regras, 'r', encoding='utf-8') as f:
                regras = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            # Se o arquivo não existe ou está vazio/corrompido, começamos com um dict vazio.
            # O programa continuará sem erro.
            pass

        # Passo 2: Adicionar a nova regra em memória.
        regras[nova_regra['entidade']] = nova_regra['categoria']

        # Passo 3: Reescrever o arquivo do zero com os dados atualizados.
        with open(caminho_arquivo_regras, 'w', encoding='utf-8') as f:
            json.dump(regras, f, indent=4, ensure_ascii=False)

        print(f"INFO: Regra salva com sucesso! Entidade '{nova_regra['entidade']}' -> Categoria '{nova_regra['categoria']}'")
        return jsonify({"status": "sucesso", "mensagem": "Regra salva com sucesso!"})

    except Exception as e:
        print(f"ERRO CRÍTICO AO SALVAR REGRA: {e}")
        return jsonify({"status": "erro", "mensagem": "Falha ao salvar a regra no servidor"}), 500


if __name__ == '__main__':
    app.run(debug=True)