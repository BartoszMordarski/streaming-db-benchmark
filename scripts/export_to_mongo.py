"""
Export data from PostgreSQL to MongoDB.
Creates 2 collections: content (with reviews) and users (with watch_history).
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.database import get_postgres_connection, get_mongodb_database
import logging
from tqdm import tqdm
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BATCH_SIZE = 1000


def clear_mongodb_collections(db):
    """Clear existing MongoDB collections."""
    logger.info("Clearing MongoDB collections...")
    db.content.drop()
    db.users.drop()
    logger.info("MongoDB collections cleared")


def export_content_collection(pg_cursor, db):
    """
    Export content with embedded studio, genre, actors, and reviews.
    """
    logger.info("Exporting content collection...")
    
    pg_cursor.execute("SELECT COUNT(*) FROM content")
    total_content = pg_cursor.fetchone()[0]
    
    pg_cursor.execute("""
        SELECT 
            c.content_id, c.title, c.content_type, c.release_year, 
            c.duration_minutes, c.rating, c.description, c.director, 
            c.country, c.language, c.view_count,
            s.studio_id, s.studio_name, s.country as studio_country, s.year_founded, s.description as studio_description,
            g.genre_id, g.genre_name, g.description as genre_description, g.popularity_score
        FROM content c
        LEFT JOIN studios s ON c.studio_id = s.studio_id
        LEFT JOIN genres g ON c.genre_id = g.genre_id
        ORDER BY c.content_id
    """)
    
    content_batch = []
    processed = 0
    
    # Fetch all content rows first
    all_content_rows = pg_cursor.fetchall()
    
    with tqdm(total=len(all_content_rows), desc="Content") as pbar:
        for row in all_content_rows:
                content_id = row[0]
                
                pg_cursor.execute("""
                    SELECT a.actor_id, a.actor_name, a.birth_year, a.nationality, ca.role_name
                    FROM content_actors ca
                    JOIN actors a ON ca.actor_id = a.actor_id
                    WHERE ca.content_id = %s
                """, (content_id,))
                actors = []
                for actor_row in pg_cursor.fetchall():
                    actors.append({
                        "actor_id": actor_row[0],
                        "actor_name": actor_row[1],
                        "birth_year": actor_row[2],
                        "nationality": actor_row[3],
                        "role_name": actor_row[4]
                    })
                
                pg_cursor.execute("""
                    SELECT r.review_id, r.user_id, u.username, r.rating, 
                           r.review_text, r.review_date, r.helpful_count
                    FROM reviews r
                    JOIN users u ON r.user_id = u.user_id
                    WHERE r.content_id = %s
                    ORDER BY r.review_date DESC
                    LIMIT 50
                """, (content_id,))
                reviews = []
                for review_row in pg_cursor.fetchall():
                    reviews.append({
                        "review_id": review_row[0],
                        "user_id": review_row[1],
                        "username": review_row[2],
                        "rating": review_row[3],
                        "review_text": review_row[4],
                        "review_date": review_row[5].isoformat() if review_row[5] else None,
                        "helpful_count": review_row[6]
                    })
                
                content_doc = {
                    "_id": f"content_{content_id}",
                    "content_id": content_id,
                    "title": row[1],
                    "content_type": row[2],
                    "release_year": row[3],
                    "duration_minutes": row[4],
                    "rating": float(row[5]) if row[5] else None,
                    "description": row[6],
                    "director": row[7],
                    "country": row[8],
                    "language": row[9],
                    "view_count": row[10],
                    "studio": {
                        "studio_id": row[11],
                        "studio_name": row[12],
                        "country": row[13],
                        "year_founded": row[14],
                        "description": row[15]
                    } if row[11] else None,
                    "genre": {
                        "genre_id": row[16],
                        "genre_name": row[17],
                        "description": row[18],
                        "popularity_score": row[19]
                    } if row[16] else None,
                    "actors": actors,
                    "reviews": reviews
                }
                
                content_batch.append(content_doc)
                processed += 1
                pbar.update(1)
                
                if len(content_batch) >= BATCH_SIZE:
                    db.content.insert_many(content_batch)
                    content_batch = []
        
        if content_batch:
            db.content.insert_many(content_batch)
    
    logger.info(f"Exported {processed} content documents")
    
    db.content.create_index("content_id")
    db.content.create_index("content_type")
    db.content.create_index("rating")
    db.content.create_index("genre.genre_name")
    logger.info("Created indexes on content collection")


def export_users_collection(pg_cursor, db):
    """
    Export users with embedded preferred_genre and watch_history.
    """
    logger.info("Exporting users collection...")
    
    pg_cursor.execute("SELECT COUNT(*) FROM users")
    total_users = pg_cursor.fetchone()[0]
    
    pg_cursor.execute("""
        SELECT 
            u.user_id, u.username, u.email, u.first_name, u.last_name, 
            u.date_of_birth, u.country, u.subscription_type, u.subscription_start, 
            u.total_watch_hours,
            g.genre_id, g.genre_name
        FROM users u
        LEFT JOIN genres g ON u.preferred_genre_id = g.genre_id
        ORDER BY u.user_id
    """)
    
    users_batch = []
    processed = 0
    
    # Fetch all user rows first
    all_user_rows = pg_cursor.fetchall()
    
    with tqdm(total=len(all_user_rows), desc="Users") as pbar:
        for row in all_user_rows:
                user_id = row[0]
                
                pg_cursor.execute("""
                    SELECT w.watch_id, w.content_id, c.title, w.watch_date, 
                           w.watch_duration_minutes, w.is_completed, w.device_type
                    FROM watch_history w
                    JOIN content c ON w.content_id = c.content_id
                    WHERE w.user_id = %s
                    ORDER BY w.watch_date DESC
                    LIMIT 50
                """, (user_id,))
                watch_history = []
                for watch_row in pg_cursor.fetchall():
                    watch_history.append({
                        "watch_id": watch_row[0],
                        "content_id": watch_row[1],
                        "content_title": watch_row[2],
                        "watch_date": watch_row[3].isoformat() if watch_row[3] else None,
                        "watch_duration_minutes": watch_row[4],
                        "is_completed": watch_row[5],
                        "device_type": watch_row[6]
                    })
                
                user_doc = {
                    "_id": f"user_{user_id}",
                    "user_id": user_id,
                    "username": row[1],
                    "email": row[2],
                    "first_name": row[3],
                    "last_name": row[4],
                    "date_of_birth": row[5].isoformat() if row[5] else None,
                    "country": row[6],
                    "subscription_type": row[7],
                    "subscription_start": row[8].isoformat() if row[8] else None,
                    "total_watch_hours": float(row[9]) if row[9] else 0,
                    "preferred_genre": {
                        "genre_id": row[10],
                        "genre_name": row[11]
                    } if row[10] else None,
                    "watch_history": watch_history
                }
                
                users_batch.append(user_doc)
                processed += 1
                pbar.update(1)
                
                if len(users_batch) >= BATCH_SIZE:
                    db.users.insert_many(users_batch)
                    users_batch = []
        
        if users_batch:
            db.users.insert_many(users_batch)
    
    logger.info(f"Exported {processed} user documents")
    
    db.users.create_index("user_id")
    db.users.create_index("username")
    db.users.create_index("email")
    db.users.create_index("subscription_type")
    logger.info("Created indexes on users collection")


def verify_export(pg_cursor, db):
    """Verify data was exported correctly."""
    logger.info("\nVerifying MongoDB export...")
    
    pg_cursor.execute("SELECT COUNT(*) FROM content")
    pg_content_count = pg_cursor.fetchone()[0]
    mongo_content_count = db.content.count_documents({})
    
    pg_cursor.execute("SELECT COUNT(*) FROM users")
    pg_users_count = pg_cursor.fetchone()[0]
    mongo_users_count = db.users.count_documents({})
    
    content_match = pg_content_count == mongo_content_count
    users_match = pg_users_count == mongo_users_count
    
    logger.info(f"  {'✓' if content_match else '✗'} content: PostgreSQL={pg_content_count:,}, MongoDB={mongo_content_count:,}")
    logger.info(f"  {'✓' if users_match else '✗'} users: PostgreSQL={pg_users_count:,}, MongoDB={mongo_users_count:,}")
    
    sample_content = db.content.find_one()
    if sample_content:
        logger.info(f"\nSample content document:")
        logger.info(f"  - Has {len(sample_content.get('actors', []))} actors")
        logger.info(f"  - Has {len(sample_content.get('reviews', []))} reviews")
    
    sample_user = db.users.find_one()
    if sample_user:
        logger.info(f"\nSample user document:")
        logger.info(f"  - Has {len(sample_user.get('watch_history', []))} watch history entries")
    
    return content_match and users_match


def main():
    """Main export function."""
    print("=" * 60)
    print("EXPORT DATA: POSTGRESQL -> MONGODB")
    print("=" * 60)
    
    try:
        pg_conn = get_postgres_connection()
        pg_cursor = pg_conn.cursor()
        
        db = get_mongodb_database()
        
        existing_collections = db.list_collection_names()
        if 'content' in existing_collections or 'users' in existing_collections:
            logger.warning("MongoDB already contains data!")
            response = input("Clear existing data and re-export? (yes/no): ")
            if response.lower() != 'yes':
                logger.info("Aborted by user")
                return
            clear_mongodb_collections(db)
        
        export_content_collection(pg_cursor, db)
        export_users_collection(pg_cursor, db)
        
        all_match = verify_export(pg_cursor, db)
        
        pg_cursor.close()
        pg_conn.close()
        
        print("=" * 60)
        if all_match:
            print("SUCCESS - Data exported to MongoDB")
        else:
            print("WARNING - Some counts don't match")
        print("=" * 60)
        
    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
        print("=" * 60)
        print("FAILED - check logs above")
        print("=" * 60)


if __name__ == "__main__":
    main()