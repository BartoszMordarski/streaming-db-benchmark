"""
Copy data from PostgreSQL to MySQL.
Reads data from PostgreSQL and inserts into MySQL with the same structure.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.database import get_postgres_connection, get_mysql_connection
import logging
from tqdm import tqdm

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BATCH_SIZE = 1000


def check_mysql_data(mysql_cursor):
    """Check if MySQL already has data."""
    mysql_cursor.execute("SELECT COUNT(*) FROM genres")
    count = mysql_cursor.fetchone()[0]
    return count > 0


def clear_mysql_data(mysql_cursor, mysql_conn):
    """Clear all data from MySQL tables."""
    logger.info("Clearing MySQL data...")
    
    mysql_cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    
    tables = ['reviews', 'watch_history', 'content_actors', 'users', 'content', 'actors', 'studios', 'genres']
    for table in tables:
        mysql_cursor.execute(f"TRUNCATE TABLE {table}")
        logger.info(f"  Cleared {table}")
    
    mysql_cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    mysql_conn.commit()
    logger.info("MySQL data cleared")


def copy_genres(pg_cursor, mysql_cursor, mysql_conn):
    """Copy genres table."""
    logger.info("Copying genres...")
    
    pg_cursor.execute("SELECT genre_id, genre_name, description, popularity_score FROM genres ORDER BY genre_id")
    genres = pg_cursor.fetchall()
    
    mysql_cursor.executemany(
        "INSERT INTO genres (genre_id, genre_name, description, popularity_score) VALUES (%s, %s, %s, %s)",
        genres
    )
    mysql_conn.commit()
    logger.info(f"Copied {len(genres)} genres")


def copy_studios(pg_cursor, mysql_cursor, mysql_conn):
    """Copy studios table."""
    logger.info("Copying studios...")
    
    pg_cursor.execute("SELECT studio_id, studio_name, country, year_founded, description FROM studios ORDER BY studio_id")
    studios = pg_cursor.fetchall()
    
    batch = []
    for studio in studios:
        batch.append(studio)
        
        if len(batch) >= BATCH_SIZE:
            mysql_cursor.executemany(
                "INSERT INTO studios (studio_id, studio_name, country, year_founded, description) VALUES (%s, %s, %s, %s, %s)",
                batch
            )
            mysql_conn.commit()
            batch = []
    
    if batch:
        mysql_cursor.executemany(
            "INSERT INTO studios (studio_id, studio_name, country, year_founded, description) VALUES (%s, %s, %s, %s, %s)",
            batch
        )
        mysql_conn.commit()
    
    logger.info(f"Copied {len(studios)} studios")


def copy_actors(pg_cursor, mysql_cursor, mysql_conn):
    """Copy actors table."""
    logger.info("Copying actors...")
    
    pg_cursor.execute("SELECT actor_id, actor_name, birth_year, nationality FROM actors ORDER BY actor_id")
    
    batch = []
    total = 0
    
    while True:
        rows = pg_cursor.fetchmany(BATCH_SIZE)
        if not rows:
            break
        
        for row in rows:
            batch.append(row)
            total += 1
        
        mysql_cursor.executemany(
            "INSERT INTO actors (actor_id, actor_name, birth_year, nationality) VALUES (%s, %s, %s, %s)",
            batch
        )
        mysql_conn.commit()
        
        if total % 10000 == 0:
            logger.info(f"  Copied {total} actors...")
        
        batch = []
    
    logger.info(f"Copied {total} actors")


def copy_content(pg_cursor, mysql_cursor, mysql_conn):
    """Copy content table."""
    logger.info("Copying content...")
    
    pg_cursor.execute("""
        SELECT content_id, title, content_type, studio_id, genre_id, release_year, 
               duration_minutes, rating, description, director, country, language, view_count 
        FROM content ORDER BY content_id
    """)
    
    batch = []
    total = 0
    
    while True:
        rows = pg_cursor.fetchmany(BATCH_SIZE)
        if not rows:
            break
        
        for row in rows:
            batch.append(row)
            total += 1
        
        mysql_cursor.executemany(
            """INSERT INTO content 
            (content_id, title, content_type, studio_id, genre_id, release_year, 
            duration_minutes, rating, description, director, country, language, view_count) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            batch
        )
        mysql_conn.commit()
        
        if total % 10000 == 0:
            logger.info(f"  Copied {total} content items...")
        
        batch = []
    
    logger.info(f"Copied {total} content items")


def copy_content_actors(pg_cursor, mysql_cursor, mysql_conn):
    """Copy content_actors table."""
    logger.info("Copying content_actors...")
    
    pg_cursor.execute("SELECT content_id, actor_id, role_name FROM content_actors ORDER BY content_id, actor_id")
    
    batch = []
    total = 0
    
    while True:
        rows = pg_cursor.fetchmany(BATCH_SIZE)
        if not rows:
            break
        
        for row in rows:
            batch.append(row)
            total += 1
        
        mysql_cursor.executemany(
            "INSERT INTO content_actors (content_id, actor_id, role_name) VALUES (%s, %s, %s)",
            batch
        )
        mysql_conn.commit()
        
        if total % 50000 == 0:
            logger.info(f"  Copied {total} cast entries...")
        
        batch = []
    
    logger.info(f"Copied {total} cast entries")


def copy_users(pg_cursor, mysql_cursor, mysql_conn):
    """Copy users table."""
    logger.info("Copying users...")
    
    pg_cursor.execute("""
        SELECT user_id, username, email, first_name, last_name, date_of_birth, 
               country, subscription_type, subscription_start, preferred_genre_id, total_watch_hours 
        FROM users ORDER BY user_id
    """)
    
    batch = []
    total = 0
    
    while True:
        rows = pg_cursor.fetchmany(BATCH_SIZE)
        if not rows:
            break
        
        for row in rows:
            batch.append(row)
            total += 1
        
        mysql_cursor.executemany(
            """INSERT INTO users 
            (user_id, username, email, first_name, last_name, date_of_birth, 
            country, subscription_type, subscription_start, preferred_genre_id, total_watch_hours) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            batch
        )
        mysql_conn.commit()
        
        if total % 50000 == 0:
            logger.info(f"  Copied {total} users...")
        
        batch = []
    
    logger.info(f"Copied {total} users")


def copy_watch_history(pg_cursor, mysql_cursor, mysql_conn):
    """Copy watch_history table."""
    logger.info("Copying watch_history...")
    
    pg_cursor.execute("""
        SELECT watch_id, user_id, content_id, watch_date, watch_duration_minutes, 
               is_completed, device_type 
        FROM watch_history ORDER BY watch_id
    """)
    
    batch = []
    total = 0
    
    while True:
        rows = pg_cursor.fetchmany(BATCH_SIZE)
        if not rows:
            break
        
        for row in rows:
            batch.append(row)
            total += 1
        
        mysql_cursor.executemany(
            """INSERT INTO watch_history 
            (watch_id, user_id, content_id, watch_date, watch_duration_minutes, 
            is_completed, device_type) 
            VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            batch
        )
        mysql_conn.commit()
        
        if total % 100000 == 0:
            logger.info(f"  Copied {total} watch history entries...")
        
        batch = []
    
    logger.info(f"Copied {total} watch history entries")


def copy_reviews(pg_cursor, mysql_cursor, mysql_conn):
    """Copy reviews table."""
    logger.info("Copying reviews...")
    
    pg_cursor.execute("""
        SELECT review_id, user_id, content_id, rating, review_text, review_date, helpful_count 
        FROM reviews ORDER BY review_id
    """)
    
    batch = []
    total = 0
    
    while True:
        rows = pg_cursor.fetchmany(BATCH_SIZE)
        if not rows:
            break
        
        for row in rows:
            batch.append(row)
            total += 1
        
        mysql_cursor.executemany(
            """INSERT INTO reviews 
            (review_id, user_id, content_id, rating, review_text, review_date, helpful_count) 
            VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            batch
        )
        mysql_conn.commit()
        
        if total % 50000 == 0:
            logger.info(f"  Copied {total} reviews...")
        
        batch = []
    
    logger.info(f"Copied {total} reviews")


def verify_copy(pg_cursor, mysql_cursor):
    """Verify that all data was copied correctly."""
    logger.info("\nVerifying data copy...")
    
    tables = ['genres', 'studios', 'actors', 'content', 'content_actors', 'users', 'watch_history', 'reviews']
    
    all_match = True
    for table in tables:
        pg_cursor.execute(f"SELECT COUNT(*) FROM {table}")
        pg_count = pg_cursor.fetchone()[0]
        
        mysql_cursor.execute(f"SELECT COUNT(*) FROM {table}")
        mysql_count = mysql_cursor.fetchone()[0]
        
        status = "OK" if pg_count == mysql_count else "MISMATCH"
        
        logger.info(f"  {table:20} PostgreSQL: {pg_count:>10,}  MySQL: {mysql_count:>10,}  [{status}]")
        
        if pg_count != mysql_count:
            all_match = False
    
    return all_match


def main():
    """Main copy function."""
    print("=" * 60)
    print("COPY DATA: POSTGRESQL -> MYSQL")
    print("=" * 60)
    
    try:
        pg_conn = get_postgres_connection()
        pg_cursor = pg_conn.cursor()
        
        mysql_conn = get_mysql_connection()
        mysql_cursor = mysql_conn.cursor()
        
        if check_mysql_data(mysql_cursor):
            logger.warning("MySQL already contains data!")
            response = input("Clear MySQL data and copy from PostgreSQL? (yes/no): ")
            if response.lower() != 'yes':
                logger.info("Aborted by user")
                return
            clear_mysql_data(mysql_cursor, mysql_conn)
        
        copy_genres(pg_cursor, mysql_cursor, mysql_conn)
        copy_studios(pg_cursor, mysql_cursor, mysql_conn)
        copy_actors(pg_cursor, mysql_cursor, mysql_conn)
        copy_content(pg_cursor, mysql_cursor, mysql_conn)
        copy_content_actors(pg_cursor, mysql_cursor, mysql_conn)
        copy_users(pg_cursor, mysql_cursor, mysql_conn)
        copy_watch_history(pg_cursor, mysql_cursor, mysql_conn)
        copy_reviews(pg_cursor, mysql_cursor, mysql_conn)
        
        all_match = verify_copy(pg_cursor, mysql_cursor)
        
        pg_cursor.close()
        pg_conn.close()
        mysql_cursor.close()
        mysql_conn.close()
        
        print("=" * 60)
        if all_match:
            print("SUCCESS - All data copied correctly")
        else:
            print("WARNING - Some counts don't match, check logs")
        print("=" * 60)
        
    except Exception as e:
        logger.error(f"Error: {e}")
        print("=" * 60)
        print("FAILED - check logs above")
        print("=" * 60)


if __name__ == "__main__":
    main()