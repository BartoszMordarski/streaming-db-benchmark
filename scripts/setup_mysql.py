import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.database import get_mysql_connection
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_tables():
    """Create tables in MySQL from schema file."""
    
    schema_file = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), 
        'sql', 
        'mysql_schema.sql'
    )
    
    if not os.path.exists(schema_file):
        logger.error(f"Schema file not found: {schema_file}")
        return False
    
    try:
        conn = get_mysql_connection()
        cursor = conn.cursor()
        
        logger.info(f"Reading schema from {schema_file}")
        with open(schema_file, 'r', encoding='utf-8') as f:
            schema_sql = f.read()
        
        logger.info("Creating tables...")
        statements = [stmt.strip() for stmt in schema_sql.split(';') if stmt.strip()]

        for statement in statements:
            if statement:
                cursor.execute(statement)
                
        conn.commit()
        
        logger.info("Tables created successfully")
        
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = DATABASE()
            ORDER BY table_name;
        """)
        tables = cursor.fetchall()
        
        logger.info(f"\nCreated tables ({len(tables)}):")
        for table in tables:
            logger.info(f"  - {table[0]}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        logger.error(f"Error creating tables: {e}")
        return False


def drop_all_tables():
    """Drop all tables from database."""
    try:
        conn = get_mysql_connection()
        cursor = conn.cursor()
        
        logger.info("Dropping all tables...")
        
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
        
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = DATABASE();
        """)
        tables = cursor.fetchall()
        
        for table in tables:
            cursor.execute(f"DROP TABLE IF EXISTS {table[0]};")
            logger.info(f"  Dropped: {table[0]}")
        
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info("All tables dropped successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error dropping tables: {e}")
        if 'conn' in locals():
            conn.rollback()
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("MYSQL TABLE SETUP")
    print("=" * 60)
    
    if len(sys.argv) > 1 and sys.argv[1] == '--delete':
        logger.info("Delete started\n")
        success = drop_all_tables()
    else:
        success = create_tables()
    
    print("=" * 60)
    if success:
        print("SUCCESS")
    else:
        print("FAILED - check logs above")
    print("=" * 60)