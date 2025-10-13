# Em: backend/run.py

from waitress import serve
from app import app

# Inicia o servidor de produção Waitress
# Ele é muito mais robusto que o servidor de desenvolvimento do Flask
if __name__ == '__main__':
    print("Iniciando servidor de produção Waitress em http://127.0.0.1:5000")
    serve(app, host='127.0.0.1', port=5000)