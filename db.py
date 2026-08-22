import logging
import sqlite3
import re

# Configuração do logger
logging.basicConfig(level=logging.INFO)

global DB, DB_FILE

# TODO change this to your database file
DB_FILE = 'taylor_swift_sql.db'

# Usar um dicionário para gerenciar a conexão e o cursor é incomum, 
# mas mantido para consistência com o código original.
DB = {} 

def connect():
    """
    Estabelece a conexão com o banco de dados SQLite.
    A row_factory é definida para permitir acesso aos resultados por nome de coluna.
    """
    global DB, DB_FILE
    
    try:
        c = sqlite3.connect(DB_FILE, check_same_thread=False)
        c.row_factory = sqlite3.Row
        DB['conn'] = c
        DB['cursor'] = c.cursor()
        logging.info('Connected to database')
    except sqlite3.Error as e:
        logging.error(f'Error connecting to database: {e}')
        raise

def execute(sql, args=None):
    """
    Executa uma query SQL.
    Normaliza espaços na query e lida com argumentos de forma padronizada.
    """
    global DB
    
    # 1. Normaliza espaços múltiplos na query SQL
    # CORREÇÃO: Uso de raw string (r'...') para eliminar o SyntaxWarning.
    sql = re.sub(r'\s+', ' ', sql).strip()
    
    # 2. Garante que args seja uma tupla ou lista vazia se for None
    if args is None:
        args = []
    
    logging.info('SQL: %s Args: %s', sql, args)
    
    # 3. Execução padronizada
    return DB['cursor'].execute(sql, args)

def commit():
    """
    Realiza o commit das transações pendentes. Útil para INSERTs, UPDATEs, DELETEs.
    """
    global DB
    if 'conn' in DB and DB['conn']:
        try:
            DB['conn'].commit()
            logging.info('Transaction committed.')
        except sqlite3.Error as e:
            logging.error(f'Error committing transaction: {e}')

def close():
    """
    Fecha a conexão com o banco de dados.
    """
    global DB
    if 'conn' in DB and DB['conn']:
        DB['conn'].close()
        logging.info('Database connection closed.')
    DB = {}