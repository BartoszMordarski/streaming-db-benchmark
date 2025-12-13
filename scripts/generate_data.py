import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.database import get_postgres_connection
from faker import Faker
import random
from datetime import datetime, timedelta
import logging
from tqdm import tqdm

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

fake = Faker()

GENRE_NAMES = [
    'Action', 'Comedy', 'Drama', 'Horror', 'Sci-Fi', 
    'Thriller', 'Romance', 'Documentary', 'Animation', 'Fantasy',
    'Mystery', 'Crime', 'Adventure', 'Biography', 'Musical',
    'War', 'Western', 'Historical', 'Sports', 'Family'
]

STUDIO_NAMES = [
    'Warner Bros', 'Universal Pictures', 'Paramount', 'Sony Pictures', 'Disney',
    'Fox', '20th Century Studios', 'Lionsgate', 'MGM', 'DreamWorks',
    'Columbia Pictures', 'New Line Cinema', 'A24', 'Neon', 'Focus Features'
]

DEVICE_TYPES = ['mobile', 'tablet', 'desktop', 'smart_tv']
SUBSCRIPTION_TYPES = ['basic', 'standard', 'premium']
CONTENT_TYPES = ['movie', 'series']

BATCH_SIZE = 1000


def check_existing_data(cursor):
    """Check if data already exists in tables."""
    cursor.execute("SELECT COUNT(*) FROM genres")
    count = cursor.fetchone()[0]
    return count > 0


def generate_genres(cursor, conn):
    """Generate 20 genres."""
    logger.info("Generating genres...")
    
    genres = []
    for name in GENRE_NAMES:
        genres.append((
            name,
            fake.text(max_nb_chars=200),
            random.randint(30, 100)
        ))
    
    cursor.executemany(
        "INSERT INTO genres (genre_name, description, popularity_score) VALUES (%s, %s, %s)",
        genres
    )
    conn.commit()
    logger.info(f"Created {len(genres)} genres")


def generate_studios(cursor, conn, count=500):
    """Generate studios."""
    logger.info(f"Generating {count} studios...")
    
    studios = []
    for i in tqdm(range(count), desc="Studios"):
        studio_name = random.choice(STUDIO_NAMES) if i % 2 == 0 else fake.company()
        studio_name = studio_name[:150]
        country = fake.country()[:50]
        
        studios.append((
            studio_name,
            country,
            random.randint(1920, 2020),
            fake.text(max_nb_chars=300)
        ))
        
        if len(studios) >= BATCH_SIZE:
            cursor.executemany(
                "INSERT INTO studios (studio_name, country, year_founded, description) VALUES (%s, %s, %s, %s)",
                studios
            )
            conn.commit()
            studios = []
    
    if studios:
        cursor.executemany(
            "INSERT INTO studios (studio_name, country, year_founded, description) VALUES (%s, %s, %s, %s)",
            studios
        )
        conn.commit()
    
    logger.info(f"Created {count} studios")


def generate_actors(cursor, conn, count=50000):
    """Generate actors."""
    logger.info(f"Generating {count} actors...")
    
    actors = []
    for i in tqdm(range(count), desc="Actors"):
        actor_name = fake.name()[:150]
        nationality = fake.country()[:50]
        
        actors.append((
            actor_name,
            random.randint(1950, 2005),
            nationality
        ))
        
        if len(actors) >= BATCH_SIZE:
            cursor.executemany(
                "INSERT INTO actors (actor_name, birth_year, nationality) VALUES (%s, %s, %s)",
                actors
            )
            conn.commit()
            actors = []
    
    if actors:
        cursor.executemany(
            "INSERT INTO actors (actor_name, birth_year, nationality) VALUES (%s, %s, %s)",
            actors
        )
        conn.commit()
    
    logger.info(f"Created {count} actors")


def generate_content(cursor, conn, count=100000):
    """Generate content."""
    logger.info(f"Generating {count} content items...")
    
    cursor.execute("SELECT studio_id FROM studios")
    studio_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT genre_id FROM genres")
    genre_ids = [row[0] for row in cursor.fetchall()]
    
    content_items = []
    for i in tqdm(range(count), desc="Content"):
        content_type = random.choice(CONTENT_TYPES)
        duration = random.randint(80, 180) if content_type == 'movie' else None
        title = fake.catch_phrase()[:255]
        director = fake.name()[:100]
        country = fake.country()[:50]
        language = fake.language_name()[:50]
        
        content_items.append((
            title,
            content_type,
            random.choice(studio_ids),
            random.choice(genre_ids),
            random.randint(1980, 2024),
            duration,
            round(random.uniform(3.0, 10.0), 1),
            fake.text(max_nb_chars=500),
            director,
            country,
            language,
            random.randint(0, 1000000)
        ))
        
        if len(content_items) >= BATCH_SIZE:
            cursor.executemany(
                """INSERT INTO content 
                (title, content_type, studio_id, genre_id, release_year, duration_minutes, 
                rating, description, director, country, language, view_count) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                content_items
            )
            conn.commit()
            content_items = []
    
    if content_items:
        cursor.executemany(
            """INSERT INTO content 
            (title, content_type, studio_id, genre_id, release_year, duration_minutes, 
            rating, description, director, country, language, view_count) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            content_items
        )
        conn.commit()
    
    logger.info(f"Created {count} content items")


def generate_content_actors(cursor, conn, count=200000):
    """Generate content-actor relationships."""
    logger.info(f"Generating {count} content-actor relationships...")
    
    cursor.execute("SELECT content_id FROM content")
    content_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT actor_id FROM actors")
    actor_ids = [row[0] for row in cursor.fetchall()]
    
    cast_entries = []
    used_pairs = set()
    
    for i in tqdm(range(count), desc="Cast"):
        attempts = 0
        while attempts < 10:
            content_id = random.choice(content_ids)
            actor_id = random.choice(actor_ids)
            pair = (content_id, actor_id)
            
            if pair not in used_pairs:
                used_pairs.add(pair)
                role_name = fake.name()[:100]
                cast_entries.append((
                    content_id,
                    actor_id,
                    role_name
                ))
                break
            attempts += 1
        
        if len(cast_entries) >= BATCH_SIZE:
            cursor.executemany(
                "INSERT INTO content_actors (content_id, actor_id, role_name) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                cast_entries
            )
            conn.commit()
            cast_entries = []
    
    if cast_entries:
        cursor.executemany(
            "INSERT INTO content_actors (content_id, actor_id, role_name) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
            cast_entries
        )
        conn.commit()
    
    logger.info(f"Created {count} cast relationships")


def generate_users(cursor, conn, count=500000):
    """Generate users."""
    logger.info(f"Generating {count} users...")
    
    cursor.execute("SELECT genre_id FROM genres")
    genre_ids = [row[0] for row in cursor.fetchall()]
    
    users = []
    for i in tqdm(range(count), desc="Users"):
        base_username = fake.user_name()
        username = (base_username + str(i))[:50]
        email = f"user{i}@{fake.free_email_domain()}"[:100]
        first_name = fake.first_name()[:50]
        last_name = fake.last_name()[:50]
        country = fake.country()[:50]
        
        users.append((
            username,
            email,
            first_name,
            last_name,
            fake.date_of_birth(minimum_age=13, maximum_age=80),
            country,
            random.choice(SUBSCRIPTION_TYPES),
            fake.date_between(start_date='-2y', end_date='today'),
            random.choice(genre_ids),
            round(random.uniform(0, 500), 2)
        ))
        
        if len(users) >= BATCH_SIZE:
            cursor.executemany(
                """INSERT INTO users 
                (username, email, first_name, last_name, date_of_birth, country, 
                subscription_type, subscription_start, preferred_genre_id, total_watch_hours) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                users
            )
            conn.commit()
            users = []
    
    if users:
        cursor.executemany(
            """INSERT INTO users 
            (username, email, first_name, last_name, date_of_birth, country, 
            subscription_type, subscription_start, preferred_genre_id, total_watch_hours) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            users
        )
        conn.commit()
    
    logger.info(f"Created {count} users")


def generate_watch_history(cursor, conn, count=2000000):
    """Generate watch history."""
    logger.info(f"Generating {count} watch history entries...")
    
    cursor.execute("SELECT user_id FROM users")
    user_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT content_id FROM content")
    content_ids = [row[0] for row in cursor.fetchall()]
    
    history = []
    for i in tqdm(range(count), desc="Watch History"):
        duration = random.randint(5, 180)
        is_completed = duration > 60
        
        history.append((
            random.choice(user_ids),
            random.choice(content_ids),
            fake.date_time_between(start_date='-1y', end_date='now'),
            duration,
            is_completed,
            random.choice(DEVICE_TYPES)
        ))
        
        if len(history) >= BATCH_SIZE:
            cursor.executemany(
                """INSERT INTO watch_history 
                (user_id, content_id, watch_date, watch_duration_minutes, is_completed, device_type) 
                VALUES (%s, %s, %s, %s, %s, %s)""",
                history
            )
            conn.commit()
            history = []
    
    if history:
        cursor.executemany(
            """INSERT INTO watch_history 
            (user_id, content_id, watch_date, watch_duration_minutes, is_completed, device_type) 
            VALUES (%s, %s, %s, %s, %s, %s)""",
            history
        )
        conn.commit()
    
    logger.info(f"Created {count} watch history entries")


def generate_reviews(cursor, conn, count=150000):
    """Generate reviews."""
    logger.info(f"Generating {count} reviews...")
    
    cursor.execute("SELECT user_id FROM users")
    user_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT content_id FROM content")
    content_ids = [row[0] for row in cursor.fetchall()]
    
    reviews = []
    used_pairs = set()
    
    for i in tqdm(range(count), desc="Reviews"):
        attempts = 0
        while attempts < 10:
            user_id = random.choice(user_ids)
            content_id = random.choice(content_ids)
            pair = (user_id, content_id)
            
            if pair not in used_pairs:
                used_pairs.add(pair)
                reviews.append((
                    user_id,
                    content_id,
                    random.randint(1, 10),
                    fake.text(max_nb_chars=500),
                    fake.date_time_between(start_date='-1y', end_date='now'),
                    random.randint(0, 100)
                ))
                break
            attempts += 1
        
        if len(reviews) >= BATCH_SIZE:
            cursor.executemany(
                """INSERT INTO reviews 
                (user_id, content_id, rating, review_text, review_date, helpful_count) 
                VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING""",
                reviews
            )
            conn.commit()
            reviews = []
    
    if reviews:
        cursor.executemany(
            """INSERT INTO reviews 
            (user_id, content_id, rating, review_text, review_date, helpful_count) 
            VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING""",
            reviews
        )
        conn.commit()
    
    logger.info(f"Created {count} reviews")


def main():
    """Main data generation function."""
    print("=" * 60)
    print("DATA GENERATION FOR POSTGRESQL")
    print("=" * 60)
    
    try:
        conn = get_postgres_connection()
        cursor = conn.cursor()
        
        if check_existing_data(cursor):
            logger.warning("Data already exists in database!")
            response = input("Delete existing data and regenerate? (yes/no): ")
            if response.lower() != 'yes':
                logger.info("Aborted by user")
                return
            
            logger.info("Deleting existing data...")
            tables = ['reviews', 'watch_history', 'content_actors', 'users', 'content', 'actors', 'studios', 'genres']
            for table in tables:
                cursor.execute(f"TRUNCATE TABLE {table} CASCADE")
            conn.commit()
            logger.info("Existing data deleted")
        
        generate_genres(cursor, conn)
        generate_studios(cursor, conn, 500)
        generate_actors(cursor, conn, 50000)
        generate_content(cursor, conn, 100000)
        generate_content_actors(cursor, conn, 200000)
        generate_users(cursor, conn, 500000)
        generate_watch_history(cursor, conn, 2000000)
        generate_reviews(cursor, conn, 150000)
        
        cursor.execute("SELECT COUNT(*) FROM genres")
        total = cursor.fetchone()[0]
        for table in ['studios', 'actors', 'content', 'content_actors', 'users', 'watch_history', 'reviews']:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            total += cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        print("=" * 60)
        print(f"SUCCESS - Generated {total:,} total records")
        print("=" * 60)
        
    except Exception as e:
        logger.error(f"Error: {e}")
        print("=" * 60)
        print("FAILED - check logs above")
        print("=" * 60)


if __name__ == "__main__":
    main()