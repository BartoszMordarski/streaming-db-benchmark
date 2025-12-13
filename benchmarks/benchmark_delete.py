"""
Benchmark DELETE queries across all databases.
Tests deletion of logically equivalent data with realistic business scenarios.
Each iteration: INSERT test data (not measured) → DELETE data (measured)

FIXED: MEDIUM now creates 2 temporary users instead of deleting production data.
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

ITERATIONS = 5
fake = Faker()


def get_valid_ids_postgres():
    """Fetch valid IDs from PostgreSQL database for test data setup."""
    conn = get_postgres_connection()
    cursor = conn.cursor()
    
    # Use TABLESAMPLE for fast random sampling on large tables
    cursor.execute("SELECT user_id FROM users TABLESAMPLE SYSTEM (1) LIMIT 500")
    user_ids = [row[0] for row in cursor.fetchall()]
    
    # Fallback if TABLESAMPLE returns too few rows
    if len(user_ids) < 100:
        cursor.execute("SELECT user_id FROM users LIMIT 500")
        user_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT content_id FROM content TABLESAMPLE SYSTEM (1) LIMIT 500")
    content_ids = [row[0] for row in cursor.fetchall()]
    
    if len(content_ids) < 100:
        cursor.execute("SELECT content_id FROM content LIMIT 500")
        content_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.close()
    conn.close()
    
    return {'user_ids': user_ids, 'content_ids': content_ids}


def get_valid_ids_mysql():
    """Fetch valid IDs from MySQL database for test data setup."""
    conn = get_mysql_connection()
    cursor = conn.cursor()
    
    # Simple LIMIT without ORDER BY RAND() - much faster on large tables
    # We just need some valid IDs, they don't need to be truly random
    cursor.execute("SELECT user_id FROM users LIMIT 500")
    user_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT content_id FROM content LIMIT 500")
    content_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.close()
    conn.close()
    
    return {'user_ids': user_ids, 'content_ids': content_ids}


# ============================================================================
# PostgreSQL Benchmarks
# ============================================================================

def benchmark_postgres():
    """Test PostgreSQL DELETE queries."""
    print("  Fetching valid IDs...")
    valid_ids = get_valid_ids_postgres()
    
    conn = get_postgres_connection()
    cursor = conn.cursor()
    results = {}
    
    # Fetch one valid genre_id for test users
    cursor.execute("SELECT preferred_genre_id FROM users WHERE preferred_genre_id IS NOT NULL LIMIT 1")
    valid_genre_id = cursor.fetchone()
    valid_genre_id = valid_genre_id[0] if valid_genre_id else None
    
    # ========================================
    # SIMPLE - Delete single watch_history entry
    # ========================================
    print("  Testing SIMPLE...")
    times = []
    for _ in range(ITERATIONS):
        user_id = random.choice(valid_ids['user_ids'])
        content_id = random.choice(valid_ids['content_ids'])
        
        # Setup: Insert watch_history entry (not measured)
        cursor.execute("""
            INSERT INTO watch_history (user_id, content_id, watch_date, watch_duration_minutes, is_completed)
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, content_id, datetime.now(), random.randint(30, 120), False))
        conn.commit()
        
        # Measure: Delete the entry
        start = time.time()
        cursor.execute(SQLQueries.DELETE_SIMPLE, (user_id, content_id))
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times)
    
    # ========================================
    # MEDIUM - Delete 2 users' data (2 watch + 2 reviews + 2 users)
    # Scenario: Remove 2 test accounts that watched same content
    # ========================================
    print("  Testing MEDIUM...")
    times = []
    for _ in range(ITERATIONS):
        content_id = random.choice(valid_ids['content_ids'])
        
        # Create 2 temporary users
        unique_suffix1 = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 4999)}"
        unique_suffix2 = f"{int(time.time() * 1000000) % 100000000}{random.randint(5000, 9999)}"
        
        # Setup: Insert 2 temporary users with watch_history and reviews (not measured)
        cursor.execute("""
            INSERT INTO users (username, email, subscription_type, preferred_genre_id)
            VALUES (%s, %s, %s, %s)
            RETURNING user_id
        """, (f"deltest_{unique_suffix1}", f"deltest_{unique_suffix1}@example.com", 'basic', valid_genre_id))
        temp_user_id1 = cursor.fetchone()[0]
        
        cursor.execute("""
            INSERT INTO users (username, email, subscription_type, preferred_genre_id)
            VALUES (%s, %s, %s, %s)
            RETURNING user_id
        """, (f"deltest_{unique_suffix2}", f"deltest_{unique_suffix2}@example.com", 'premium', valid_genre_id))
        temp_user_id2 = cursor.fetchone()[0]
        
        # Add watch_history for both users
        cursor.execute("""
            INSERT INTO watch_history (user_id, content_id, watch_date, watch_duration_minutes, is_completed)
            VALUES (%s, %s, %s, %s, %s), (%s, %s, %s, %s, %s)
        """, (temp_user_id1, content_id, datetime.now(), random.randint(30, 120), True,
              temp_user_id2, content_id, datetime.now(), random.randint(30, 120), True))
        
        # Add reviews for both users
        cursor.execute("""
            INSERT INTO reviews (user_id, content_id, rating, review_text, review_date)
            VALUES (%s, %s, %s, %s, %s), (%s, %s, %s, %s, %s)
        """, (temp_user_id1, content_id, random.randint(1, 10), fake.text(max_nb_chars=100), datetime.now(),
              temp_user_id2, content_id, random.randint(1, 10), fake.text(max_nb_chars=100), datetime.now()))
        conn.commit()
        
        # Measure: Delete BOTH users' data (2 watch + 2 reviews + 2 users = 6 rows)
        start = time.time()
        cursor.execute("DELETE FROM watch_history WHERE user_id IN (%s, %s)", (temp_user_id1, temp_user_id2))
        cursor.execute("DELETE FROM reviews WHERE user_id IN (%s, %s)", (temp_user_id1, temp_user_id2))
        cursor.execute("DELETE FROM users WHERE user_id IN (%s, %s)", (temp_user_id1, temp_user_id2))
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times)
    
    # ========================================
    # COMPLEX - Delete user account (GDPR)
    # Scenario: User closes account, remove all their data
    # ========================================
    print("  Testing COMPLEX...")
    times = []
    
    for _ in range(ITERATIONS):
        content_id = random.choice(valid_ids['content_ids'])
        
        # Setup: Insert temporary user with watch_history and reviews (not measured)
        unique_suffix = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 9999)}"
        cursor.execute("""
            INSERT INTO users (username, email, subscription_type, preferred_genre_id)
            VALUES (%s, %s, %s, %s)
            RETURNING user_id
        """, (f"deltest_{unique_suffix}", f"deltest_{unique_suffix}@example.com", 
              'premium', valid_genre_id))
        temp_user_id = cursor.fetchone()[0]
        
        cursor.execute("""
            INSERT INTO watch_history (user_id, content_id, watch_date, watch_duration_minutes, is_completed)
            VALUES (%s, %s, %s, %s, %s)
        """, (temp_user_id, content_id, datetime.now(), random.randint(30, 120), True))
        
        cursor.execute("""
            INSERT INTO reviews (user_id, content_id, rating, review_text, review_date)
            VALUES (%s, %s, %s, %s, %s)
        """, (temp_user_id, content_id, random.randint(1, 10), fake.text(max_nb_chars=100), datetime.now()))
        conn.commit()
        
        # Measure: Delete all user data (1 watch + 1 review + 1 user = 3 rows)
        start = time.time()
        cursor.execute(SQLQueries.DELETE_COMPLEX_REVIEWS, (temp_user_id,))
        cursor.execute(SQLQueries.DELETE_COMPLEX_WATCH, (temp_user_id,))
        cursor.execute(SQLQueries.DELETE_COMPLEX_USER, (temp_user_id,))
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['complex'] = mean(times)
    
    cursor.close()
    conn.close()
    return results


# ============================================================================
# MySQL Benchmarks
# ============================================================================

def benchmark_mysql():
    """Test MySQL DELETE queries."""
    print("  Fetching valid IDs...")
    valid_ids = get_valid_ids_mysql()
    
    conn = get_mysql_connection()
    cursor = conn.cursor()
    results = {}
    
    # Fetch one valid genre_id for test users
    cursor.execute("SELECT preferred_genre_id FROM users WHERE preferred_genre_id IS NOT NULL LIMIT 1")
    valid_genre_id = cursor.fetchone()
    valid_genre_id = valid_genre_id[0] if valid_genre_id else None
    
    # ========================================
    # SIMPLE - Delete single watch_history entry
    # ========================================
    print("  Testing SIMPLE...")
    times = []
    for _ in range(ITERATIONS):
        user_id = random.choice(valid_ids['user_ids'])
        content_id = random.choice(valid_ids['content_ids'])
        
        # Setup: Insert watch_history entry (not measured)
        cursor.execute("""
            INSERT INTO watch_history (user_id, content_id, watch_date, watch_duration_minutes, is_completed)
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, content_id, datetime.now(), random.randint(30, 120), False))
        conn.commit()
        
        # Measure: Delete the entry
        start = time.time()
        cursor.execute(SQLQueries.DELETE_SIMPLE, (user_id, content_id))
        conn.commit()
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times)
    
    # ========================================
    # MEDIUM - Delete 2 users' data (2 watch + 2 reviews + 2 users)
    # Scenario: Remove 2 test accounts that watched same content
    # ========================================
    print("  Testing MEDIUM...")
    times = []
    for _ in range(ITERATIONS):
        content_id = random.choice(valid_ids['content_ids'])
        
        # Create 2 temporary users
        unique_suffix1 = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 4999)}"
        unique_suffix2 = f"{int(time.time() * 1000000) % 100000000}{random.randint(5000, 9999)}"
        
        # Setup: Insert 2 temporary users with watch_history and reviews (not measured)
        cursor.execute("""
            INSERT INTO users (username, email, subscription_type, preferred_genre_id)
            VALUES (%s, %s, %s, %s)
        """, (f"deltest_{unique_suffix1}", f"deltest_{unique_suffix1}@example.com", 'basic', valid_genre_id))
        temp_user_id1 = cursor.lastrowid
        
        cursor.execute("""
            INSERT INTO users (username, email, subscription_type, preferred_genre_id)
            VALUES (%s, %s, %s, %s)
        """, (f"deltest_{unique_suffix2}", f"deltest_{unique_suffix2}@example.com", 'premium', valid_genre_id))
        temp_user_id2 = cursor.lastrowid
        
        # Add watch_history for both users
        cursor.execute("""
            INSERT INTO watch_history (user_id, content_id, watch_date, watch_duration_minutes, is_completed)
            VALUES (%s, %s, %s, %s, %s), (%s, %s, %s, %s, %s)
        """, (temp_user_id1, content_id, datetime.now(), random.randint(30, 120), True,
              temp_user_id2, content_id, datetime.now(), random.randint(30, 120), True))
        
        # Add reviews for both users
        cursor.execute("""
            INSERT INTO reviews (user_id, content_id, rating, review_text, review_date)
            VALUES (%s, %s, %s, %s, %s), (%s, %s, %s, %s, %s)
        """, (temp_user_id1, content_id, random.randint(1, 10), fake.text(max_nb_chars=100), datetime.now(),
              temp_user_id2, content_id, random.randint(1, 10), fake.text(max_nb_chars=100), datetime.now()))
        conn.commit()
        
        # Measure: Delete BOTH users' data (2 watch + 2 reviews + 2 users = 6 rows)
        start = time.time()
        cursor.execute("START TRANSACTION")
        cursor.execute("DELETE FROM watch_history WHERE user_id IN (%s, %s)", (temp_user_id1, temp_user_id2))
        cursor.execute("DELETE FROM reviews WHERE user_id IN (%s, %s)", (temp_user_id1, temp_user_id2))
        cursor.execute("DELETE FROM users WHERE user_id IN (%s, %s)", (temp_user_id1, temp_user_id2))
        cursor.execute("COMMIT")
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times)
    
    # ========================================
    # COMPLEX - Delete user account (GDPR)
    # Scenario: User closes account, remove all their data
    # ========================================
    print("  Testing COMPLEX...")
    times = []
    
    for _ in range(ITERATIONS):
        content_id = random.choice(valid_ids['content_ids'])
        
        # Setup: Insert temporary user with watch_history and reviews (not measured)
        unique_suffix = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 9999)}"
        cursor.execute("""
            INSERT INTO users (username, email, subscription_type, preferred_genre_id)
            VALUES (%s, %s, %s, %s)
        """, (f"deltest_{unique_suffix}", f"deltest_{unique_suffix}@example.com", 
              'premium', valid_genre_id))
        temp_user_id = cursor.lastrowid
        
        cursor.execute("""
            INSERT INTO watch_history (user_id, content_id, watch_date, watch_duration_minutes, is_completed)
            VALUES (%s, %s, %s, %s, %s)
        """, (temp_user_id, content_id, datetime.now(), random.randint(30, 120), True))
        
        cursor.execute("""
            INSERT INTO reviews (user_id, content_id, rating, review_text, review_date)
            VALUES (%s, %s, %s, %s, %s)
        """, (temp_user_id, content_id, random.randint(1, 10), fake.text(max_nb_chars=100), datetime.now()))
        conn.commit()
        
        # Measure: Delete all user data (1 watch + 1 review + 1 user = 3 rows)
        start = time.time()
        cursor.execute("START TRANSACTION")
        cursor.execute(SQLQueries.DELETE_COMPLEX_REVIEWS, (temp_user_id,))
        cursor.execute(SQLQueries.DELETE_COMPLEX_WATCH, (temp_user_id,))
        cursor.execute(SQLQueries.DELETE_COMPLEX_USER, (temp_user_id,))
        cursor.execute("COMMIT")
        times.append((time.time() - start) * 1000)
    results['complex'] = mean(times)
    
    cursor.close()
    conn.close()
    return results


# ============================================================================
# MongoDB Benchmarks
# ============================================================================

def benchmark_mongodb():
    """Test MongoDB DELETE queries."""
    db = get_mongodb_database()
    results = {}
    
    # Get some valid IDs for test data
    users = list(db.users.find({}, {"user_id": 1}).limit(500))
    content_docs = list(db.content.find({}, {"content_id": 1}).limit(500))
    
    user_ids = [u['user_id'] for u in users if 'user_id' in u]
    content_ids = [c['content_id'] for c in content_docs if 'content_id' in c]
    
    # ========================================
    # SIMPLE - Delete single watch_history entry
    # ========================================
    print("  Testing SIMPLE...")
    times = []
    for _ in range(ITERATIONS):
        user_id = random.choice(user_ids)
        content_id = random.choice(content_ids)
        
        # Setup: Add watch_history entry to user (not measured)
        db.users.update_one(
            {"user_id": user_id},
            {"$push": {
                "watch_history": {
                    "watch_id": random.randint(1, 999999),
                    "content_id": content_id,
                    "watch_date": datetime.now().isoformat(),
                    "watch_duration_minutes": random.randint(30, 120),
                    "is_completed": False
                }
            }}
        )
        
        # Measure: Delete the entry
        start = time.time()
        MongoDBQueries.delete_simple(db, user_id, content_id)
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times)
    
    # ========================================
    # MEDIUM - Delete 2 users' data
    # ========================================
    print("  Testing MEDIUM...")
    times = []
    for _ in range(ITERATIONS):
        content_id = random.choice(content_ids)
        
        # Create 2 temporary users
        temp_user_id1 = random.randint(100000, 499999)
        temp_user_id2 = random.randint(500000, 999999)
        unique_suffix1 = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 4999)}"
        unique_suffix2 = f"{int(time.time() * 1000000) % 100000000}{random.randint(5000, 9999)}"
        
        # Setup: Insert 2 temporary users with watch_history (not measured)
        db.users.insert_one({
            'user_id': temp_user_id1,
            'username': f"deltest_{unique_suffix1}",
            'email': f"deltest_{unique_suffix1}@example.com",
            'subscription_type': 'basic',
            'watch_history': [{
                'watch_id': random.randint(1, 999999),
                'content_id': content_id,
                'watch_date': datetime.now().isoformat(),
                'watch_duration_minutes': random.randint(30, 120),
                'is_completed': True
            }]
        })
        
        db.users.insert_one({
            'user_id': temp_user_id2,
            'username': f"deltest_{unique_suffix2}",
            'email': f"deltest_{unique_suffix2}@example.com",
            'subscription_type': 'premium',
            'watch_history': [{
                'watch_id': random.randint(1, 999999),
                'content_id': content_id,
                'watch_date': datetime.now().isoformat(),
                'watch_duration_minutes': random.randint(30, 120),
                'is_completed': True
            }]
        })
        
        # Add reviews for both users to content
        db.content.update_one(
            {"content_id": content_id},
            {"$push": {
                "reviews": {
                    "$each": [
                        {
                            "review_id": random.randint(1, 999999),
                            "user_id": temp_user_id1,
                            "rating": random.randint(1, 10),
                            "review_text": fake.text(max_nb_chars=100),
                            "review_date": datetime.now().isoformat()
                        },
                        {
                            "review_id": random.randint(1, 999999),
                            "user_id": temp_user_id2,
                            "rating": random.randint(1, 10),
                            "review_text": fake.text(max_nb_chars=100),
                            "review_date": datetime.now().isoformat()
                        }
                    ]
                }
            }}
        )
        
        # Measure: Delete BOTH users' data
        start = time.time()
        MongoDBQueries.delete_complex(db, temp_user_id1)
        MongoDBQueries.delete_complex(db, temp_user_id2)
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times)
    
    # ========================================
    # COMPLEX - Delete user account (GDPR)
    # ========================================
    print("  Testing COMPLEX...")
    times = []
    for _ in range(ITERATIONS):
        content_id = random.choice(content_ids)
        
        # Setup: Insert temporary user with watch_history and reviews (not measured)
        temp_user_id = random.randint(100000, 999999)
        unique_suffix = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 9999)}"
        
        db.users.insert_one({
            'user_id': temp_user_id,
            'username': f"deltest_{unique_suffix}",
            'email': f"deltest_{unique_suffix}@example.com",
            'subscription_type': 'premium',
            'watch_history': [{
                'watch_id': random.randint(1, 999999),
                'content_id': content_id,
                'watch_date': datetime.now().isoformat(),
                'watch_duration_minutes': random.randint(30, 120),
                'is_completed': True
            }]
        })
        
        db.content.update_one(
            {"content_id": content_id},
            {"$push": {
                "reviews": {
                    "review_id": random.randint(1, 999999),
                    "user_id": temp_user_id,
                    "rating": random.randint(1, 10),
                    "review_text": fake.text(max_nb_chars=100),
                    "review_date": datetime.now().isoformat()
                }
            }}
        )
        
        # Measure: Delete all user data
        start = time.time()
        MongoDBQueries.delete_complex(db, temp_user_id)
        times.append((time.time() - start) * 1000)
    results['complex'] = mean(times)
    
    return results


# ============================================================================
# CouchDB Benchmarks
# ============================================================================

def benchmark_couchdb():
    """Test CouchDB DELETE queries."""
    server = get_couchdb_server()
    content_db = server['content']
    users_db = server['users']
    results = {}
    
    # Get some valid IDs for test data
    user_ids = []
    content_ids = []
    
    try:
        for doc_id in list(users_db)[:500]:
            doc = users_db[doc_id]
            if 'user_id' in doc:
                user_ids.append(doc['user_id'])
        
        for doc_id in list(content_db)[:500]:
            doc = content_db[doc_id]
            if 'content_id' in doc:
                content_ids.append(doc['content_id'])
    except:
        pass
    
    # ========================================
    # SIMPLE - Delete single watch_history entry
    # ========================================
    print("  Testing SIMPLE...")
    times = []
    for _ in range(ITERATIONS):
        user_id = random.choice(user_ids)
        content_id = random.choice(content_ids)
        
        # Setup: Add watch_history entry to user (not measured)
        user_docs = list(users_db.find({"selector": {"user_id": user_id}, "limit": 1}))
        if user_docs:
            user_doc = user_docs[0]
            if 'watch_history' not in user_doc:
                user_doc['watch_history'] = []
            user_doc['watch_history'].append({
                'watch_id': random.randint(1, 999999),
                'content_id': content_id,
                'watch_date': datetime.now().isoformat(),
                'watch_duration_minutes': random.randint(30, 120),
                'is_completed': False
            })
            users_db.save(user_doc)
        
        # Measure: Delete the entry
        start = time.time()
        CouchDBQueries.delete_simple(users_db, user_id, content_id)
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times)
    
    # ========================================
    # MEDIUM - Delete 2 users' data
    # ========================================
    print("  Testing MEDIUM...")
    times = []
    for _ in range(ITERATIONS):
        content_id = random.choice(content_ids)
        
        # Create 2 temporary users
        temp_user_id1 = random.randint(100000, 499999)
        temp_user_id2 = random.randint(500000, 999999)
        unique_suffix1 = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 4999)}"
        unique_suffix2 = f"{int(time.time() * 1000000) % 100000000}{random.randint(5000, 9999)}"
        
        # Setup: Insert 2 temporary users with watch_history (not measured)
        temp_user1 = {
            'user_id': temp_user_id1,
            'username': f"deltest_{unique_suffix1}",
            'email': f"deltest_{unique_suffix1}@example.com",
            'subscription_type': 'basic',
            'watch_history': [{
                'watch_id': random.randint(1, 999999),
                'content_id': content_id,
                'watch_date': datetime.now().isoformat(),
                'watch_duration_minutes': random.randint(30, 120),
                'is_completed': True
            }]
        }
        users_db.save(temp_user1)
        
        temp_user2 = {
            'user_id': temp_user_id2,
            'username': f"deltest_{unique_suffix2}",
            'email': f"deltest_{unique_suffix2}@example.com",
            'subscription_type': 'premium',
            'watch_history': [{
                'watch_id': random.randint(1, 999999),
                'content_id': content_id,
                'watch_date': datetime.now().isoformat(),
                'watch_duration_minutes': random.randint(30, 120),
                'is_completed': True
            }]
        }
        users_db.save(temp_user2)
        
        # Add reviews for both users
        content_docs = list(content_db.find({"selector": {"content_id": content_id}, "limit": 1}))
        if content_docs:
            content_doc = content_docs[0]
            if 'reviews' not in content_doc:
                content_doc['reviews'] = []
            content_doc['reviews'].extend([
                {
                    'review_id': random.randint(1, 999999),
                    'user_id': temp_user_id1,
                    'rating': random.randint(1, 10),
                    'review_text': fake.text(max_nb_chars=100),
                    'review_date': datetime.now().isoformat()
                },
                {
                    'review_id': random.randint(1, 999999),
                    'user_id': temp_user_id2,
                    'rating': random.randint(1, 10),
                    'review_text': fake.text(max_nb_chars=100),
                    'review_date': datetime.now().isoformat()
                }
            ])
            content_db.save(content_doc)
        
        # Measure: Delete BOTH users' data
        start = time.time()
        CouchDBQueries.delete_complex(content_db, users_db, temp_user_id1)
        CouchDBQueries.delete_complex(content_db, users_db, temp_user_id2)
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times)
    
    # ========================================
    # COMPLEX - Delete user account (GDPR)
    # ========================================
    print("  Testing COMPLEX...")
    times = []
    for _ in range(ITERATIONS):
        content_id = random.choice(content_ids)
        
        # Setup: Insert temporary user with watch_history and reviews (not measured)
        temp_user_id = random.randint(100000, 999999)
        unique_suffix = f"{int(time.time() * 1000000) % 100000000}{random.randint(1000, 9999)}"
        
        temp_user = {
            'user_id': temp_user_id,
            'username': f"deltest_{unique_suffix}",
            'email': f"deltest_{unique_suffix}@example.com",
            'subscription_type': 'premium',
            'watch_history': [{
                'watch_id': random.randint(1, 999999),
                'content_id': content_id,
                'watch_date': datetime.now().isoformat(),
                'watch_duration_minutes': random.randint(30, 120),
                'is_completed': True
            }]
        }
        users_db.save(temp_user)
        
        content_docs = list(content_db.find({"selector": {"content_id": content_id}, "limit": 1}))
        if content_docs:
            content_doc = content_docs[0]
            if 'reviews' not in content_doc:
                content_doc['reviews'] = []
            content_doc['reviews'].append({
                'review_id': random.randint(1, 999999),
                'user_id': temp_user_id,
                'rating': random.randint(1, 10),
                'review_text': fake.text(max_nb_chars=100),
                'review_date': datetime.now().isoformat()
            })
            content_db.save(content_doc)
        
        # Measure: Delete all user data
        start = time.time()
        CouchDBQueries.delete_complex(content_db, users_db, temp_user_id)
        times.append((time.time() - start) * 1000)
    results['complex'] = mean(times)
    
    return results


# ============================================================================
# Main Execution
# ============================================================================

if __name__ == "__main__":
    print("="*60)
    print("DELETE OPERATIONS BENCHMARK")
    print(f"Running {ITERATIONS} iterations per query")
    print("Note: Each iteration does INSERT (setup) + DELETE (measured)")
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
    with open('results/delete_benchmark.csv', 'w', newline='') as f:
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
    print("✓ Results saved to results/delete_benchmark.csv")
    print("="*60)