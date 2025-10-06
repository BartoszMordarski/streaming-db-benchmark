import psycopg2
import mysql.connector
from pymongo import MongoClient
import couchdb
from typing import Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================
# PostgrSQL
# ============================================

POSTGRES_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'streamingdb',
    'user': 'user',
    'password': 'pass'
}

def get_postgres_connection():
    """
    Returns:
        psycopg2.connection: Connection object to PostgreSQL
    """
    try:
        conn = psycopg2.connect(**POSTGRES_CONFIG)
        logger.info("Connected to postgres")
        return conn
    except psycopg2.Error as e:
        logger.error(f"Error connecting with PostgreSQL: {e}")
        raise


def test_postgres_connection():
    try:
        conn = get_postgres_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        logger.info(f"PostgreSQL version: {version[0]}")
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Test PostgreSQL failed: {e}")
        return False


# ============================================
# MYSQL
# ============================================

MYSQL_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'database': 'streamingdb',
    'user': 'user',
    'password': 'pass'
}

def get_mysql_connection():
    """    
    Returns:
        mysql.connector.connection: Connection object to MySQL
    """
    try:
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        logger.info("Connected to MySQL")
        return conn
    except mysql.connector.Error as e:
        logger.error(f"Error connecting to MySQL: {e}")
        raise


def test_mysql_connection():
    try:
        conn = get_mysql_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION();")
        version = cursor.fetchone()
        logger.info(f"MySQL version: {version[0]}")
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Test MySQL failed: {e}")
        return False


# ============================================
# MONGODB
# ============================================

MONGODB_CONFIG = {
    'host': 'localhost',
    'port': 27017,
    'username': 'user',
    'password': 'pass',
    'database': 'streamingdb',
    'authSource': 'admin'
}

def get_mongodb_client():
    """   
    Returns:
        pymongo.MongoClient: MongoDB client
    """
    try:
        connection_string = (
            f"mongodb://{MONGODB_CONFIG['username']}:{MONGODB_CONFIG['password']}"
            f"@{MONGODB_CONFIG['host']}:{MONGODB_CONFIG['port']}"
            f"/?authSource={MONGODB_CONFIG['authSource']}"
        )
        client = MongoClient(connection_string)
        client.admin.command('ping')
        logger.info("Connected to MongoDB")
        return client
    except Exception as e:
        logger.error(f"Error connecting to MongoDB: {e}")
        raise


def get_mongodb_database():
    """
    Returns:
        pymongo.database.Database: database MongoDB
    """
    client = get_mongodb_client()
    return client[MONGODB_CONFIG['database']]


def test_mongodb_connection():
    try:
        client = get_mongodb_client()
        db = client[MONGODB_CONFIG['database']]
        collections = db.list_collection_names()
        logger.info(f"MongoDB collections: {collections if collections else 'no collections'}")
        client.close()
        return True
    except Exception as e:
        logger.error(f"Test MongoDB failed: {e}")
        return False


# ============================================
# COUCHDB
# ============================================

COUCHDB_CONFIG = {
    'host': 'localhost',
    'port': 5984,
    'username': 'user',
    'password': 'pass',
    'database': 'streamingdb'
}

def get_couchdb_server():
    """
    Returns:
        couchdb.Server: server object of CouchDB
    """
    try:
        url = f"http://{COUCHDB_CONFIG['username']}:{COUCHDB_CONFIG['password']}@{COUCHDB_CONFIG['host']}:{COUCHDB_CONFIG['port']}/"
        server = couchdb.Server(url)
        _ = server.version()
        logger.info("Connected to CouchDB")
        return server
    except Exception as e:
        logger.error(f"Error connecting to CouchDB: {e}")
        raise


def get_couchdb_database(create_if_missing=True):
    """
    Args:
        create_if_missing (bool)
        
    Returns:
        couchdb.Database: Baza danych CouchDB
    """
    server = get_couchdb_server()
    db_name = COUCHDB_CONFIG['database']
    
    if db_name in server:
        return server[db_name]
    elif create_if_missing:
        logger.info(f"Creating CouchDB: {db_name}")
        return server.create(db_name)
    else:
        raise Exception(f"Database {db_name} does not exist in CouchDB")


def test_couchdb_connection():
    try:
        server = get_couchdb_server()
        version = server.version()
        logger.info(f"CouchDB version: {version}")
        return True
    except Exception as e:
        logger.error(f"Test CouchDB failed: {e}")
        return False


# ============================================
# TESTY WSZYSTKICH POŁĄCZEŃ
# ============================================

def test_all_connections():
    """
    Returns:
        dict: Dictionary with results for each database
    """
    results = {
        'PostgreSQL': test_postgres_connection(),
        'MySQL': test_mysql_connection(),
        'MongoDB': test_mongodb_connection(),
        'CouchDB': test_couchdb_connection()
    }
    
    print("\n" + "="*50)
    print("Results of connection tests:")
    print("="*50)
    for db, status in results.items():
        value = "CONNECTED" if status else "NOT CONNECTED"
        print(f"{value} {db}: {'OK' if status else 'ERROR'}")
    print("="*50 + "\n")
    
    return results



if __name__ == "__main__":
    print("Testing database connections\n")
    test_all_connections()