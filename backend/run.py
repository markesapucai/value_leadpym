from waitress import serve
from app import create_app # Importa a FÁBRICA, não o app

app = create_app() # Chama a fábrica para construir o app

if __name__ == '__main__':
    print("Iniciando servidor de produção Waitress em http://127.0.0.1:5000")
    serve(app, host='127.0.0.1', port=5000)