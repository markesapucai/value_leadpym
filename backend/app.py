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
CORS(app, resources={r"/*": {"origins": "*"}})

@app.route('/upload', methods=['POST'])
def upload_extrato():
    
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

        # --- Loop para processar cada arquivo individualmente ---
        for i, arquivo in enumerate(arquivos):
            caminho_temporario = os.path.join("temp", f"{i}_{arquivo.filename}")
            arquivo.save(caminho_temporario)
            caminhos_temporarios.append(caminho_temporario)

            # A lógica da IA e do Parser agora roda DENTRO do loop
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
                avisos_consolidados.append(f"Falha ao processar '{arquivo.filename}': A IA não conseguiu ler o arquivo.")
                continue
            
            df_limpo, avisos_arquivo = parse_universal_extrato(caminho_temporario, mapeamento_colunas)
            avisos_consolidados.extend(avisos_arquivo)

            if df_limpo is not None and not df_limpo.empty:
                lista_de_dataframes.append(df_limpo)
    
        # --- Consolidação de todos os resultados ---
        if not lista_de_dataframes:
            return jsonify({"erro": "Nenhum dos arquivos enviados pôde ser processado com sucesso.", "avisos": avisos_consolidados}), 400

        df_consolidado = pd.concat(lista_de_dataframes, ignore_index=True)
        df_consolidado = df_consolidado.sort_values(by='Data', ascending=True).reset_index(drop=True)
        
        resultado_analise = analisar_fluxo_de_caixa(df_consolidado, saldo_inicial)
        
        resposta_final = { "analise": resultado_analise, "avisos": avisos_consolidados }
        
        return jsonify(resposta_final)

    except Exception as e:
        tb_str = traceback.format_exc()
        print(f"--- ERRO CRÍTICO CAPTURADO NO BLOCO GERAL ---\n{tb_str}\n---------------------------------") # CÂMERA DE ERRO
        return jsonify({"erro": "Ocorreu um erro crítico no servidor. Verifique o console do backend.", "traceback": tb_str}), 500
    finally:
        for caminho in caminhos_temporarios:
            if os.path.exists(caminho):
                os.remove(caminho)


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