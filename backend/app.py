'''
from flask import Flask, request, jsonify
import pandas as pd
import os

# 1. Importar a biblioteca CORS que acabamos de instalar
from flask_cors import CORS

# Importamos as funções que você já criou!
from parser_bb_pf import parse_extrato_banco_do_brasil_pf
from universal_script import analisar_fluxo_de_caixa

# Cria a nossa aplicação "garçom"
app = Flask(__name__)

# 2. "Envelopar" a aplicação com o CORS. Isso diz ao "porteiro" para aceitar as requisições.
CORS(app)


# Define a "rota" ou o "caminho" que o frontend vai chamar
@app.route('/upload', methods=['POST'])
def upload_extrato():
    # (O resto do seu código permanece exatamente igual)
    if 'extrato' not in request.files:
        return jsonify({"erro": "Nenhum arquivo enviado"}), 400
    
    arquivo = request.files['extrato']
    
    if arquivo.filename == '':
        return jsonify({"erro": "Nome de arquivo vazio"}), 400

    caminho_temporario = os.path.join("temp", arquivo.filename)
    os.makedirs("temp", exist_ok=True)
    arquivo.save(caminho_temporario)
    
    try:
        df_limpo = parse_extrato_banco_do_brasil_pf(caminho_temporario)
        
        if df_limpo is None:
            raise ValueError("O parser não conseguiu processar o arquivo.")

        resultado_analise = analisar_fluxo_de_caixa(df_limpo)
        
        return jsonify(resultado_analise)

    except Exception as e:
        return jsonify({"erro": f"Falha no processamento: {str(e)}"}), 500
    finally:
        if os.path.exists(caminho_temporario):
            os.remove(caminho_temporario)


# Bloco para rodar o servidor de teste
if __name__ == '__main__':
    app.run(debug=True)
'''

'''from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import os

app = Flask(__name__)
CORS(app)

@app.route('/upload', methods=['POST'])
def upload_extrato_detetive():
    if 'extrato' not in request.files:
        return jsonify({"erro": "Nenhum arquivo enviado"}), 400
    
    arquivo = request.files['extrato']
    
    if arquivo.filename == '':
        return jsonify({"erro": "Nome de arquivo vazio"}), 400

    caminho_temporario = os.path.join("temp", arquivo.filename)
    os.makedirs("temp", exist_ok=True)
    arquivo.save(caminho_temporario)
    
    print("--- MODO DETETIVE ATIVADO ---")
    print(f"Arquivo '{arquivo.filename}' recebido e salvo em '{caminho_temporario}'")
    
    try:
        # Vamos tentar ler a planilha. Tente ajustar o número do 'header'.
        # Se os títulos estiverem na linha 10 do Excel, use header=9.
        header_row = 0
        df = pd.read_excel(caminho_temporario, header=header_row)
        
        print("\n[SUCESSO] Planilha lida!")
        print("Colunas encontradas:", list(df.columns))
        print("\nPrimeiras linhas da tabela:")
        print(df.head().to_string())
        
        # Se chegou até aqui, a leitura funcionou.
        return jsonify({
            "status": "SUCESSO NA LEITURA",
            "colunas_encontradas": list(df.columns)
        })

    except Exception as e:
        # Se der erro, vamos imprimir o erro completo no terminal
        print("\n[ERRO] Ocorreu uma falha ao ler ou processar a planilha.")
        # O traceback será impresso automaticamente pelo Flask no terminal
        raise e # Força o erro a aparecer no log do Flask
    finally:
        if os.path.exists(caminho_temporario):
            os.remove(caminho_temporario)

if __name__ == '__main__':
    app.run(debug=True)'''

'''
from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import os

from parsers import parse_extrato_banco_do_brasil_pf # Importa o parser
from o_script_universal import analisar_fluxo_de_caixa # Importa o analisador

app = Flask(__name__)
CORS(app)

@app.route('/upload', methods=['POST'])
def upload_extrato():
    if 'extrato' not in request.files:
        return jsonify({"erro": "Nenhum arquivo enviado"}), 400
    
    arquivo = request.files['extrato']
    
    if arquivo.filename == '':
        return jsonify({"erro": "Nome de arquivo vazio"}), 400

    caminho_temporario = os.path.join("temp", arquivo.filename)
    os.makedirs("temp", exist_ok=True)
    arquivo.save(caminho_temporario)
    
    try:
        # Passo 1: Usa o PARSER corrigido
        df_limpo = parse_extrato_banco_do_brasil_pf(caminho_temporario)
        
        if df_limpo is None or df_limpo.empty:
            raise ValueError("O parser não conseguiu extrair nenhuma transação válida do arquivo.")

        # Passo 2: Usa o SCRIPT UNIVERSAL com os dados já limpos
        resultado_analise = analisar_fluxo_de_caixa(df_limpo)
        
        # Passo 3: Devolve o resultado final em formato JSON
        return jsonify(resultado_analise)

    except Exception as e:
        # Em caso de erro, devolve uma mensagem clara
        print(f"ERRO NO BACKEND: {e}") # Imprime o erro no terminal para depuração
        return jsonify({"erro": f"Falha no processamento do backend: {str(e)}"}), 500
    finally:
        if os.path.exists(caminho_temporario):
            os.remove(caminho_temporario)

if __name__ == '__main__':
    app.run(debug=True)'''

# app.py - VERSÃO QUE RETORNA AVISOS
from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import os

from parsers import parse_extrato_banco_do_brasil_pf, parse_extrato_sorveteria
from o_script_universal import analisar_fluxo_de_caixa

app = Flask(__name__)
CORS(app)

@app.route('/upload', methods=['POST'])
def upload_extrato():
    # ... (código de recebimento do arquivo continua o mesmo) ...
    if 'extrato' not in request.files: #... (código omitido para brevidade)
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
        # AGORA RECEBEMOS DOIS VALORES DO PARSER
        if tipo_planilha == 'bb_pf':
            df_limpo, avisos = parse_extrato_banco_do_brasil_pf(caminho_temporario)
        elif tipo_planilha == 'sorveteria':
            df_limpo, avisos = parse_extrato_sorveteria(caminho_temporario)
        else:
            avisos = ["Erro: Tipo de planilha desconhecido."]
        
        resultado_analise = None
        if df_limpo is not None and not df_limpo.empty:
            resultado_analise = analisar_fluxo_de_caixa(df_limpo)
        
        return jsonify({ "analise": resultado_analise, "avisos": avisos })

    except Exception as e:
        print(f"ERRO NO BACKEND: {e}")
        return jsonify({"erro": f"Falha no processamento do backend: {str(e)}"}), 500
    finally:
        if os.path.exists(caminho_temporario):
            os.remove(caminho_temporario)

if __name__ == '__main__':
    app.run(debug=True)   