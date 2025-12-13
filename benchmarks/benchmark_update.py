"""
Benchmark UPDATE queries across all databases.
Tests realistic business scenarios with logically equivalent operations.
"""
import time
import csv
import random
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import datetime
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
    """Fetch valid IDs for realistic UPDATE scenarios."""
    conn = get_postgres_connection()
    cursor = conn.cursor()
    
    # SIMPLE: Get content IDs
    cursor.execute("SELECT content_id FROM content ORDER BY RANDOM() LIMIT 200")
    content_ids = [row[0] for row in cursor.fetchall()]
    
    # MEDIUM: Get user-content pairs from watch_history (user is actually watching this content)
    cursor.execute("""
        SELECT wh.user_id, wh.content_id
        FROM watch_history wh
        WHERE wh.is_completed = FALSE
        ORDER BY RANDOM()
        LIMIT 200
    """)
    user_content_pairs = [(row[0], row[1]) for row in cursor.fetchall()]
    
    # COMPLEX: Get user-content pairs from reviews (user has reviewed this content)
    cursor.execute("""
        SELECT r.user_id, r.content_id
        FROM reviews r
        ORDER BY RANDOM()
        LIMIT 200
    """)
    review_pairs = [(row[0], row[1]) for row in cursor.fetchall()]
    
    cursor.close()
    conn.close()
    
    return {
        'content_ids': content_ids,
        'user_content_pairs': user_content_pairs,
        'review_pairs': review_pairs
    }


def get_valid_ids_mysql():
    """Fetch valid IDs for realistic UPDATE scenarios."""
    conn = get_mysql_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT content_id FROM content ORDER BY RAND() LIMIT 200")
    content_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("""
        SELECT wh.user_id, wh.content_id
        FROM watch_history wh
        WHERE wh.is_completed = FALSE
        ORDER BY RAND()
        LIMIT 200
    """)
    user_content_pairs = [(row[0], row[1]) for row in cursor.fetchall()]
    
    cursor.execute("""
        SELECT r.user_id, r.content_id
        FROM reviews r
        ORDER BY RAND()
        LIMIT 200
    """)
    review_pairs = [(row[0], row[1]) for row in cursor.fetchall()]
    
    cursor.close()
    conn.close()
    
    return {
        'content_ids': content_ids,
        'user_content_pairs': user_content_pairs,
        'review_pairs': review_pairs
    }


def benchmark_postgres():
    """Test PostgreSQL UPDATE queries with business scenarios."""
    print("  Fetching valid IDs...")
    valid_ids = get_valid_ids_postgres()
    
    conn = get_postgres_connection()
    cursor = conn.cursor()
    results = {}
    
    # SIMPLE - Admin corrects content rating
    print("  Testing SIMPLE...")
    times = []
    for i in range(ITERATIONS):
        if not valid_ids['content_ids']:
            break
        content_id = valid_ids['content_ids'][i % len(valid_ids['content_ids'])]
        new_rating = round(random.uniform(6.0, 10.0), 1)
        
        start = time.time()
        cursor.execute(SQLQueries.UPDATE_SIMPLE, (new_rating, content_id))
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times) if times else 0
    
    # MEDIUM - User completes watching content
    print("  Testing MEDIUM...")
    times = []
    for i in range(ITERATIONS):
        if not valid_ids['user_content_pairs']:
            break
        user_id, content_id = valid_ids['user_content_pairs'][i % len(valid_ids['user_content_pairs'])]
        
        is_completed = True
        watch_duration = random.randint(90, 180)  # Realistic movie duration
        hours_to_add = round(watch_duration / 60.0, 2)
        
        start = time.time()
        cursor.execute(SQLQueries.UPDATE_MEDIUM_POSTGRES, 
                      (is_completed, watch_duration, user_id, content_id, hours_to_add))
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times) if times else 0
    
    # COMPLEX - User updates review, system recalculates rating
    print("  Testing COMPLEX...")
    times = []
    for i in range(ITERATIONS):
        if not valid_ids['review_pairs']:
            print("  ⚠ No user-content review pairs found, skipping COMPLEX")
            results['complex'] = 0
            break
            
        user_id, content_id = valid_ids['review_pairs'][i % len(valid_ids['review_pairs'])]
        
        new_rating = random.randint(1, 10)
        new_review_text = fake.text(max_nb_chars=150)[:200]
        
        start = time.time()
        cursor.execute(SQLQueries.UPDATE_COMPLEX_POSTGRES,
                      (new_rating, new_review_text, user_id, content_id))
        conn.commit()
        times.append((time.time() - start) * 1000)
    
    if times:
        results['complex'] = mean(times)
    
    cursor.close()
    conn.close()
    return results


def benchmark_mysql():
    """Test MySQL UPDATE queries with business scenarios."""
    print("  Fetching valid IDs...")
    valid_ids = get_valid_ids_mysql()
    
    conn = get_mysql_connection()
    cursor = conn.cursor()
    results = {}
    
    # SIMPLE - Admin corrects content rating
    print("  Testing SIMPLE...")
    times = []
    for i in range(ITERATIONS):
        if not valid_ids['content_ids']:
            break
        content_id = valid_ids['content_ids'][i % len(valid_ids['content_ids'])]
        new_rating = round(random.uniform(6.0, 10.0), 1)
        
        start = time.time()
        cursor.execute(SQLQueries.UPDATE_SIMPLE, (new_rating, content_id))
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times) if times else 0
    
    # MEDIUM - User completes watching content
    print("  Testing MEDIUM...")
    times = []
    for i in range(ITERATIONS):
        if not valid_ids['user_content_pairs']:
            break
        user_id, content_id = valid_ids['user_content_pairs'][i % len(valid_ids['user_content_pairs'])]
        
        is_completed = True
        watch_duration = random.randint(90, 180)
        hours_to_add = round(watch_duration / 60.0, 2)
        
        start = time.time()
        cursor.execute("START TRANSACTION;")
        cursor.execute(SQLQueries.UPDATE_MEDIUM_MYSQL_WATCH,
                      (is_completed, watch_duration, user_id, content_id))
        cursor.execute(SQLQueries.UPDATE_MEDIUM_MYSQL_USER,
                      (hours_to_add, user_id))
        cursor.execute("COMMIT;")
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times) if times else 0
    
    # COMPLEX - User updates review, system recalculates rating
    print("  Testing COMPLEX...")
    times = []
    for i in range(ITERATIONS):
        if not valid_ids['review_pairs']:
            print("  ⚠ No user-content review pairs found, skipping COMPLEX")
            results['complex'] = 0
            break
            
        user_id, content_id = valid_ids['review_pairs'][i % len(valid_ids['review_pairs'])]
        
        new_rating = random.randint(1, 10)
        new_review_text = fake.text(max_nb_chars=150)[:200]
        
        start = time.time()
        cursor.execute("START TRANSACTION;")
        cursor.execute(SQLQueries.UPDATE_COMPLEX_MYSQL_REVIEW,
                      (new_rating, new_review_text, user_id, content_id))
        cursor.execute(SQLQueries.UPDATE_COMPLEX_MYSQL_CONTENT,
                      (content_id, content_id))
        cursor.execute("COMMIT;")
        times.append((time.time() - start) * 1000)
    
    if times:
        results['complex'] = mean(times)
    
    cursor.close()
    conn.close()
    return results


def benchmark_mongodb():
    """Test MongoDB UPDATE queries with business scenarios."""
    db = get_mongodb_database()
    results = {}
    
    print("  Fetching valid IDs...")
    
    # SIMPLE: Get content IDs
    content_ids = [doc['content_id'] for doc in db.content.find({}, {'content_id': 1}).limit(200)]
    
    # MEDIUM: Get user-content pairs where watch_history exists and is not completed
    user_content_pairs = []
    users_with_history = db.users.find(
        {"watch_history": {"$exists": True, "$ne": []}},
        {"user_id": 1, "watch_history": 1}
    ).limit(200)
    
    for user_doc in users_with_history:
        for watch_item in user_doc.get('watch_history', []):
            if not watch_item.get('is_completed', False):
                user_content_pairs.append((user_doc['user_id'], watch_item['content_id']))
    
    # COMPLEX: Get user-content pairs from reviews
    review_pairs = []
    content_with_reviews = db.content.find(
        {"reviews": {"$exists": True, "$ne": []}},
        {"content_id": 1, "reviews.user_id": 1}
    ).limit(200)
    
    for content_doc in content_with_reviews:
        for review in content_doc.get('reviews', []):
            review_pairs.append((review['user_id'], content_doc['content_id']))
    
    # SIMPLE - Admin corrects content rating
    print("  Testing SIMPLE...")
    times = []
    for i in range(ITERATIONS):
        if not content_ids:
            break
        content_id = content_ids[i % len(content_ids)]
        new_rating = round(random.uniform(6.0, 10.0), 1)
        
        start = time.time()
        MongoDBQueries.update_simple(db, content_id, new_rating)
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times) if times else 0
    
    # MEDIUM - User completes watching content
    print("  Testing MEDIUM...")
    times = []
    for i in range(ITERATIONS):
        if not user_content_pairs:
            break
        user_id, content_id = user_content_pairs[i % len(user_content_pairs)]
        
        is_completed = True
        watch_duration = random.randint(90, 180)
        hours_to_add = round(watch_duration / 60.0, 2)
        
        start = time.time()
        MongoDBQueries.update_medium(db, user_id, content_id, is_completed, 
                                    watch_duration, hours_to_add)
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times) if times else 0
    
    # COMPLEX - User updates review, system recalculates rating
    print("  Testing COMPLEX...")
    times = []
    for i in range(ITERATIONS):
        if not review_pairs:
            print("  ⚠ No user-content review pairs found, skipping COMPLEX")
            results['complex'] = 0
            break
            
        user_id, content_id = review_pairs[i % len(review_pairs)]
        
        new_rating = random.randint(1, 10)
        new_review_text = fake.text(max_nb_chars=150)[:200]
        
        start = time.time()
        MongoDBQueries.update_complex(db, user_id, content_id, new_rating, new_review_text)
        times.append((time.time() - start) * 1000)
    
    if times:
        results['complex'] = mean(times)
    
    return results


def benchmark_couchdb():
    """Test CouchDB UPDATE queries with business scenarios."""
    server = get_couchdb_server()
    content_db = server['content']
    users_db = server['users']
    results = {}
    
    print("  Fetching valid IDs...")
    
    # SIMPLE: Get content IDs
    content_ids = []
    
    # MEDIUM: Get user-content pairs from users with incomplete watch_history
    user_content_pairs = []
    
    # COMPLEX: Get user-content pairs from reviews
    review_pairs = []
    
    try:
        for doc_id in list(content_db)[:200]:
            doc = content_db[doc_id]
            if 'content_id' in doc:
                content_ids.append(doc['content_id'])
                
                # Collect review pairs
                if doc.get('reviews'):
                    for review in doc['reviews']:
                        review_pairs.append((review.get('user_id'), doc['content_id']))
        
        for doc_id in list(users_db)[:200]:
            doc = users_db[doc_id]
            if 'user_id' in doc and doc.get('watch_history'):
                for watch_item in doc['watch_history']:
                    if not watch_item.get('is_completed', False):
                        user_content_pairs.append((doc['user_id'], watch_item['content_id']))
    except Exception as e:
        print(f"  ⚠ Error fetching CouchDB data: {e}")
    
    # SIMPLE - Admin corrects content rating
    print("  Testing SIMPLE...")
    times = []
    for i in range(ITERATIONS):
        if not content_ids:
            break
        content_id = content_ids[i % len(content_ids)]
        new_rating = round(random.uniform(6.0, 10.0), 1)
        
        start = time.time()
        CouchDBQueries.update_simple(content_db, content_id, new_rating)
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times) if times else 0
    
    # MEDIUM - User completes watching content
    print("  Testing MEDIUM...")
    times = []
    for i in range(ITERATIONS):
        if not user_content_pairs:
            break
        user_id, content_id = user_content_pairs[i % len(user_content_pairs)]
        
        is_completed = True
        watch_duration = random.randint(90, 180)
        hours_to_add = round(watch_duration / 60.0, 2)
        
        start = time.time()
        CouchDBQueries.update_medium(users_db, user_id, content_id, is_completed,
                                    watch_duration, hours_to_add)
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times) if times else 0
    
    # COMPLEX - User updates review, system recalculates rating
    print("  Testing COMPLEX...")
    times = []
    for i in range(ITERATIONS):
        if not review_pairs:
            print("  ⚠ No user-content review pairs found, skipping COMPLEX")
            results['complex'] = 0
            break
            
        user_id, content_id = review_pairs[i % len(review_pairs)]
        
        new_rating = random.randint(1, 10)
        new_review_text = fake.text(max_nb_chars=150)[:200]
        
        start = time.time()
        CouchDBQueries.update_complex(content_db, user_id, content_id, new_rating, new_review_text)
        times.append((time.time() - start) * 1000)
    
    if times:
        results['complex'] = mean(times)
    
    return results


if __name__ == "__main__":
    print("="*60)
    print("UPDATE OPERATIONS BENCHMARK - BUSINESS SCENARIOS")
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
    with open('results/update_benchmark.csv', 'w', newline='') as f:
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
    print("✓ Results saved to results/update_benchmark.csv")
    print("="*60)