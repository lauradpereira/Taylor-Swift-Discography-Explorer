#! /usr/bin/python3
import logging
# Corrigido: Importar 'app' em vez de 'APP'
from app import app
import db

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO,
                      format='%(asctime)s - %(levelname)s - %(message)s',
                      datefmt='%Y-%m-%d %H:%M:%S')
    db.connect()
    # Corrigido: Executar 'app.run' em vez de 'APP.run'
    app.run(host='0.0.0.0', port=9000)