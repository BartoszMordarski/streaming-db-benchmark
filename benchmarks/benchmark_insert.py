"""
Benchmark INSERT queries across all databases.
Tests insertion of logically equivalent data across SQL and NoSQL databases.
"""
import time
import csv
import random
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import datetime, timedelta
from statistics import mean
from faker import Faker
from config.database import (
    get_postgres_connection, 
    get_mysql_connection, 
    get_mongodb_database, 
    get_couchdb_server
)
from benchmarks.queries import SQLQueries, MongoDBQueries, CouchDBQueries

ITERATIONS = 100
fake = Faker()


def get_valid_ids_postgres():
    """Fetch valid IDs from PostgreSQL database."""
    conn = get_postgres_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT studio_id FROM studios ORDER BY RANDOM() LIMIT 100")
    studio_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT genre_id FROM genres ORDER BY RANDOM() LIMIT 100")
    genre_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT actor_id FROM actors ORDER BY RANDOM() LIMIT 500")
    actor_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT user_id FROM users ORDER BY RANDOM() LIMIT 500")
    user_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT content_id FROM content ORDER BY RANDOM() LIMIT 500")
    content_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.close()
    conn.close()
    
    return {
        'studio_ids': studio_ids,
        'genre_ids': genre_ids,
        'actor_ids': actor_ids,
        'user_ids': user_ids,
        'content_ids': content_ids
    }


def get_valid_ids_mysql():
    """Fetch valid IDs from MySQL database."""
    conn = get_mysql_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT studio_id FROM studios ORDER BY RAND() LIMIT 100")
    studio_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT genre_id FROM genres ORDER BY RAND() LIMIT 100")
    genre_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT actor_id FROM actors ORDER BY RAND() LIMIT 500")
    actor_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT user_id FROM users ORDER BY RAND() LIMIT 500")
    user_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT content_id FROM content ORDER BY RAND() LIMIT 500")
    content_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.close()
    conn.close()
    
    return {
        'studio_ids': studio_ids,
        'genre_ids': genre_ids,
        'actor_ids': actor_ids,
        'user_ids': user_ids,
        'content_ids': content_ids
    }


def generate_content_data(valid_ids):
    """Generate random content data for INSERT."""
    return {
        'title': fake.catch_phrase()[:255],
        'content_type': random.choice(['movie', 'series']),
        'studio_id': random.choice(valid_ids['studio_ids']),
        'genre_id': random.choice(valid_ids['genre_ids']),
        'release_year': random.randint(2000, 2024),
        'duration_minutes': random.randint(80, 180),
        'rating': round(random.uniform(5.0, 10.0), 1),
        'description': fake.text(max_nb_chars=200),
        'director': fake.name()[:100],
        'country': fake.country()[:50],
        'language': fake.language_name()[:50]
    }


def generate_user_data(valid_ids):
    """Generate random user data for INSERT with UNIQUE username/email."""
    # Generate unique suffix to avoid UNIQUE constraint violations
    unique_suffix = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 9999)}"
    
    return {
        'username': f"{fake.user_name()[:35]}_{unique_suffix}"[:50],
        'email': f"{fake.user_name()[:35]}_{unique_suffix}@example.com"[:100],
        'first_name': fake.first_name()[:50],
        'last_name': fake.last_name()[:50],
        'date_of_birth': fake.date_of_birth(minimum_age=18, maximum_age=80).strftime('%Y-%m-%d'),
        'country': fake.country()[:50],
        'subscription_type': random.choice(['basic', 'standard', 'premium']),
        'subscription_start': fake.date_this_year().strftime('%Y-%m-%d'),
        'preferred_genre_id': random.choice(valid_ids['genre_ids']),
        'total_watch_hours': round(random.uniform(0, 500), 2)
    }


def benchmark_postgres():
    """Test PostgreSQL INSERT queries."""
    print("  Fetching valid IDs...")
    valid_ids = get_valid_ids_postgres()
    
    conn = get_postgres_connection()
    cursor = conn.cursor()
    results = {}
    
    # SIMPLE - Single table insert
    print("  Testing SIMPLE...")
    times = []
    for _ in range(ITERATIONS):
        data = generate_content_data(valid_ids)
        values = (data['title'], data['content_type'], data['studio_id'], data['genre_id'],
                 data['release_year'], data['duration_minutes'], data['rating'],
                 data['description'], data['director'], data['country'], data['language'])
        
        start = time.time()
        cursor.execute(SQLQueries.INSERT_SIMPLE, values)
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times)
    
    # MEDIUM - Insert user + watch_history (single query with CTE)
    print("  Testing MEDIUM...")
    times = []
    for _ in range(ITERATIONS):
        user_data = generate_user_data(valid_ids)
        
        # 14 parameters: 10 for user + 4 for watch_history
        values = (
            user_data['username'], user_data['email'], user_data['first_name'],
            user_data['last_name'], user_data['date_of_birth'], user_data['country'],
            user_data['subscription_type'], user_data['subscription_start'],
            user_data['preferred_genre_id'], user_data['total_watch_hours'],
            random.choice(valid_ids['content_ids']),
            datetime.now(),
            random.randint(30, 120),
            random.choice([True, False])
        )
        
        start = time.time()
        cursor.execute(SQLQueries.INSERT_MEDIUM_POSTGRES, values)
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times)
    
    # COMPLEX - Insert content + 3 actors + 2 reviews (single query with CTE)
    print("  Testing COMPLEX...")
    times = []
    for _ in range(ITERATIONS):
        content_data = generate_content_data(valid_ids)
        
        # Use random.sample() to guarantee unique IDs
        unique_actor_ids = random.sample(valid_ids['actor_ids'], 3)
        unique_user_ids = random.sample(valid_ids['user_ids'], 2)
        
        # 25 parameters: 11 content + 6 actors (3x2) + 8 reviews (2x4)
        values = (
            # Content (11 params)
            content_data['title'], content_data['content_type'], content_data['studio_id'],
            content_data['genre_id'], content_data['release_year'], content_data['duration_minutes'],
            content_data['rating'], content_data['description'], content_data['director'],
            content_data['country'], content_data['language'],
            # Actor 1 (2 params)
            unique_actor_ids[0], fake.job()[:100],
            # Actor 2 (2 params)
            unique_actor_ids[1], fake.job()[:100],
            # Actor 3 (2 params)
            unique_actor_ids[2], fake.job()[:100],
            # Review 1 (4 params)
            unique_user_ids[0], random.randint(1, 10),
            fake.text(max_nb_chars=100), datetime.now(),
            # Review 2 (4 params)
            unique_user_ids[1], random.randint(1, 10),
            fake.text(max_nb_chars=100), datetime.now()
        )
        
        start = time.time()
        cursor.execute(SQLQueries.INSERT_COMPLEX_POSTGRES, values)
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['complex'] = mean(times)
    
    cursor.close()
    conn.close()
    return results


def benchmark_mysql():
    """Test MySQL INSERT queries."""
    print("  Fetching valid IDs...")
    valid_ids = get_valid_ids_mysql()
    
    conn = get_mysql_connection()
    cursor = conn.cursor()
    results = {}
    
    # SIMPLE - Single table insert
    print("  Testing SIMPLE...")
    times = []
    for _ in range(ITERATIONS):
        data = generate_content_data(valid_ids)
        values = (data['title'], data['content_type'], data['studio_id'], data['genre_id'],
                 data['release_year'], data['duration_minutes'], data['rating'],
                 data['description'], data['director'], data['country'], data['language'])
        
        start = time.time()
        cursor.execute(SQLQueries.INSERT_SIMPLE, values)
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times)
    
    # MEDIUM - Insert user + watch_history (transaction with LAST_INSERT_ID)
    print("  Testing MEDIUM...")
    times = []
    for _ in range(ITERATIONS):
        user_data = generate_user_data(valid_ids)
        user_values = (user_data['username'], user_data['email'], user_data['first_name'],
                      user_data['last_name'], user_data['date_of_birth'], user_data['country'],
                      user_data['subscription_type'], user_data['subscription_start'],
                      user_data['preferred_genre_id'], user_data['total_watch_hours'])
        
        watch_values = (
            random.choice(valid_ids['content_ids']),
            datetime.now(),
            random.randint(30, 120),
            random.choice([True, False])
        )
        
        start = time.time()
        cursor.execute("START TRANSACTION;")
        cursor.execute(SQLQueries.INSERT_MEDIUM_MYSQL_USER, user_values)
        cursor.execute(SQLQueries.INSERT_MEDIUM_MYSQL_WATCH, watch_values)
        cursor.execute("COMMIT;")
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times)
    
    # COMPLEX - Insert content + actors + reviews (transaction with LAST_INSERT_ID)
    print("  Testing COMPLEX...")
    times = []
    for _ in range(ITERATIONS):
        content_data = generate_content_data(valid_ids)
        content_values = (content_data['title'], content_data['content_type'], content_data['studio_id'],
                         content_data['genre_id'], content_data['release_year'], content_data['duration_minutes'],
                         content_data['rating'], content_data['description'], content_data['director'],
                         content_data['country'], content_data['language'])
        
        # Use random.sample() to guarantee unique IDs
        unique_actor_ids = random.sample(valid_ids['actor_ids'], 3)
        unique_user_ids = random.sample(valid_ids['user_ids'], 2)
        
        # 3 actors (6 params total)
        actor_values = (
            unique_actor_ids[0], fake.job()[:100],
            unique_actor_ids[1], fake.job()[:100],
            unique_actor_ids[2], fake.job()[:100]
        )
        
        # 2 reviews (8 params total)
        review_values = (
            unique_user_ids[0], random.randint(1, 10),
            fake.text(max_nb_chars=100), datetime.now(),
            unique_user_ids[1], random.randint(1, 10),
            fake.text(max_nb_chars=100), datetime.now()
        )
        
        start = time.time()
        cursor.execute("START TRANSACTION;")
        cursor.execute(SQLQueries.INSERT_COMPLEX_MYSQL_CONTENT, content_values)
        cursor.execute(SQLQueries.INSERT_COMPLEX_MYSQL_ACTORS, actor_values)
        cursor.execute(SQLQueries.INSERT_COMPLEX_MYSQL_REVIEWS, review_values)
        cursor.execute("COMMIT;")
        times.append((time.time() - start) * 1000)
    results['complex'] = mean(times)
    
    cursor.close()
    conn.close()
    return results


def benchmark_mongodb():
    """Test MongoDB INSERT queries."""
    db = get_mongodb_database()
    results = {}
    
    # Get some valid IDs for references
    studios = list(db.content.find({}, {"studio.studio_id": 1, "studio.studio_name": 1}).limit(100))
    genres = list(db.content.find({}, {"genre.genre_id": 1, "genre.genre_name": 1}).limit(100))
    
    # SIMPLE - Single document
    print("  Testing SIMPLE...")
    times = []
    for _ in range(ITERATIONS):
        data = {
            'content_id': random.randint(100000, 999999),
            'title': fake.catch_phrase()[:255],
            'content_type': random.choice(['movie', 'series']),
            'release_year': random.randint(2000, 2024),
            'duration_minutes': random.randint(80, 180),
            'rating': round(random.uniform(5.0, 10.0), 1),
            'description': fake.text(max_nb_chars=200),
            'director': fake.name()[:100],
            'country': fake.country()[:50],
            'language': fake.language_name()[:50]
        }
        
        start = time.time()
        MongoDBQueries.insert_simple(db, data)
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times)
    
    # MEDIUM - User with embedded watch_history
    print("  Testing MEDIUM...")
    times = []
    for _ in range(ITERATIONS):
        unique_suffix = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 9999)}"
        
        user_data = {
            'user_id': random.randint(100000, 999999),
            'username': f"{fake.user_name()[:35]}_{unique_suffix}"[:50],
            'email': f"{fake.user_name()[:35]}_{unique_suffix}@example.com"[:100],
            'first_name': fake.first_name()[:50],
            'last_name': fake.last_name()[:50],
            'date_of_birth': fake.date_of_birth(minimum_age=18, maximum_age=80).isoformat(),
            'country': fake.country()[:50],
            'subscription_type': random.choice(['basic', 'standard', 'premium']),
            'subscription_start': fake.date_this_year().isoformat(),
            'preferred_genre': random.choice(genres).get('genre', {}) if genres else {},
            'total_watch_hours': round(random.uniform(0, 500), 2),
            'watch_history': [{
                'watch_id': random.randint(1, 999999),
                'content_id': random.randint(1, 10000),
                'watch_date': datetime.now().isoformat(),
                'watch_duration_minutes': random.randint(30, 120),
                'is_completed': random.choice([True, False])
            }]
        }
        
        start = time.time()
        MongoDBQueries.insert_medium(db, user_data)
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times)
    
    # COMPLEX - Content with embedded studio, genre, actors, reviews
    print("  Testing COMPLEX...")
    times = []
    for _ in range(ITERATIONS):
        studio = random.choice(studios).get('studio', {}) if studios else {}
        genre = random.choice(genres).get('genre', {}) if genres else {}
        
        content_data = {
            'content_id': random.randint(100000, 999999),
            'title': fake.catch_phrase()[:255],
            'content_type': random.choice(['movie', 'series']),
            'release_year': random.randint(2000, 2024),
            'duration_minutes': random.randint(80, 180),
            'rating': round(random.uniform(5.0, 10.0), 1),
            'description': fake.text(max_nb_chars=200),
            'director': fake.name()[:100],
            'country': fake.country()[:50],
            'language': fake.language_name()[:50],
            'studio': studio,
            'genre': genre,
            'actors': [
                {
                    'actor_id': random.randint(1, 1000), 
                    'actor_name': fake.name()[:150],
                    'role_name': fake.job()[:100]
                }
                for _ in range(3)
            ],
            'reviews': [
                {
                    'review_id': random.randint(1, 999999),
                    'user_id': random.randint(1, 10000),
                    'rating': random.randint(1, 10),
                    'review_text': fake.text(max_nb_chars=100),
                    'review_date': datetime.now().isoformat()
                }
                for _ in range(2)
            ]
        }
        
        start = time.time()
        MongoDBQueries.insert_complex(db, content_data)
        times.append((time.time() - start) * 1000)
    results['complex'] = mean(times)
    
    return results


def benchmark_couchdb():
    """Test CouchDB INSERT queries."""
    server = get_couchdb_server()
    content_db = server['content']
    users_db = server['users']
    results = {}
    
    # Get some valid data for references
    studios = []
    genres = []
    try:
        for doc_id in list(content_db)[:100]:
            doc = content_db[doc_id]
            if 'studio' in doc:
                studios.append(doc['studio'])
            if 'genre' in doc:
                genres.append(doc['genre'])
    except:
        pass
    
    # SIMPLE - Single document
    print("  Testing SIMPLE...")
    times = []
    for _ in range(ITERATIONS):
        data = {
            'content_id': random.randint(100000, 999999),
            'title': fake.catch_phrase()[:255],
            'content_type': random.choice(['movie', 'series']),
            'release_year': random.randint(2000, 2024),
            'duration_minutes': random.randint(80, 180),
            'rating': round(random.uniform(5.0, 10.0), 1),
            'description': fake.text(max_nb_chars=200),
            'director': fake.name()[:100],
            'country': fake.country()[:50],
            'language': fake.language_name()[:50]
        }
        
        start = time.time()
        CouchDBQueries.insert_simple(content_db, data)
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times)
    
    # MEDIUM - User with embedded watch_history
    print("  Testing MEDIUM...")
    times = []
    for _ in range(ITERATIONS):
        unique_suffix = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 9999)}"
        
        user_data = {
            'user_id': random.randint(100000, 999999),
            'username': f"{fake.user_name()[:35]}_{unique_suffix}"[:50],
            'email': f"{fake.user_name()[:35]}_{unique_suffix}@example.com"[:100],
            'first_name': fake.first_name()[:50],
            'last_name': fake.last_name()[:50],
            'date_of_birth': fake.date_of_birth(minimum_age=18, maximum_age=80).isoformat(),
            'country': fake.country()[:50],
            'subscription_type': random.choice(['basic', 'standard', 'premium']),
            'subscription_start': fake.date_this_year().isoformat(),
            'preferred_genre': random.choice(genres) if genres else {},
            'total_watch_hours': round(random.uniform(0, 500), 2),
            'watch_history': [{
                'watch_id': random.randint(1, 999999),
                'content_id': random.randint(1, 10000),
                'watch_date': datetime.now().isoformat(),
                'watch_duration_minutes': random.randint(30, 120),
                'is_completed': random.choice([True, False])
            }]
        }
        
        start = time.time()
        CouchDBQueries.insert_medium(users_db, user_data)
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times)
    
    # COMPLEX - Content with embedded studio, genre, actors, reviews
    print("  Testing COMPLEX...")
    times = []
    for _ in range(ITERATIONS):
        content_data = {
            'content_id': random.randint(100000, 999999),
            'title': fake.catch_phrase()[:255],
            'content_type': random.choice(['movie', 'series']),
            'release_year': random.randint(2000, 2024),
            'duration_minutes': random.randint(80, 180),
            'rating': round(random.uniform(5.0, 10.0), 1),
            'description': fake.text(max_nb_chars=200),
            'director': fake.name()[:100],
            'country': fake.country()[:50],
            'language': fake.language_name()[:50],
            'studio': random.choice(studios) if studios else {},
            'genre': random.choice(genres) if genres else {},
            'actors': [
                {
                    'actor_id': random.randint(1, 1000), 
                    'actor_name': fake.name()[:150],
                    'role_name': fake.job()[:100]
                }
                for _ in range(3)
            ],
            'reviews': [
                {
                    'review_id': random.randint(1, 999999),
                    'user_id': random.randint(1, 10000),
                    'rating': random.randint(1, 10),
                    'review_text': fake.text(max_nb_chars=100),
                    'review_date': datetime.now().isoformat()
                }
                for _ in range(2)
            ]
        }
        
        start = time.time()
        CouchDBQueries.insert_complex(content_db, content_data)
        times.append((time.time() - start) * 1000)
    results['complex'] = mean(times)
    
    return results


if __name__ == "__main__":
    print("="*60)
    print("INSERT OPERATIONS BENCHMARK")
    print(f"Running {ITERATIONS} iterations per query")
    print("="*60)
    
    all_results = {}
    
    # PostgreSQL
    print("\n[1/4] Testing PostgreSQL...")
    all_results['PostgreSQL'] = benchmark_postgres()
    print(f"  ✓ Simple:  {all_results['PostgreSQL']['simple']:.2f} ms")
    print(f"  ✓ Medium:  {all_results['PostgreSQL']['medium']:.2f} ms")
    print(f"  ✓ Complex: {all_results['PostgreSQL']['complex']:.2f} ms")
    
    # MySQL
    print("\n[2/4] Testing MySQL...")
    all_results['MySQL'] = benchmark_mysql()
    print(f"  ✓ Simple:  {all_results['MySQL']['simple']:.2f} ms")
    print(f"  ✓ Medium:  {all_results['MySQL']['medium']:.2f} ms")
    print(f"  ✓ Complex: {all_results['MySQL']['complex']:.2f} ms")
    
    # MongoDB
    print("\n[3/4] Testing MongoDB...")
    all_results['MongoDB'] = benchmark_mongodb()
    print(f"  ✓ Simple:  {all_results['MongoDB']['simple']:.2f} ms")
    print(f"  ✓ Medium:  {all_results['MongoDB']['medium']:.2f} ms")
    print(f"  ✓ Complex: {all_results['MongoDB']['complex']:.2f} ms")
    
    # CouchDB
    print("\n[4/4] Testing CouchDB...")
    all_results['CouchDB'] = benchmark_couchdb()
    print(f"  ✓ Simple:  {all_results['CouchDB']['simple']:.2f} ms")
    print(f"  ✓ Medium:  {all_results['CouchDB']['medium']:.2f} ms")
    print(f"  ✓ Complex: {all_results['CouchDB']['complex']:.2f} ms")
    
    # Save to CSV
    with open('results/insert_benchmark.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['database', 'simple_ms', 'medium_ms', 'complex_ms'])
        for db_name, results in all_results.items():
            writer.writerow([
                db_name,
                f"{results['simple']:.2f}",
                f"{results['medium']:.2f}",
                f"{results['complex']:.2f}"
            ])
    
    print("\n" + "="*60)
    print("✓ Results saved to results/insert_benchmark.csv")
    print("="*60)