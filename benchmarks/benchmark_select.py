"""
Benchmark SELECT queries across all databases.
Tests both exact field projection (A) and full document retrieval (B) for NoSQL.
"""
import time
import csv
from statistics import mean
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database import (
    get_postgres_connection, 
    get_mysql_connection, 
    get_mongodb_database, 
    get_couchdb_server
)
from benchmarks.queries import SQLQueries, MongoDBQueries, CouchDBQueries

ITERATIONS = 10

def benchmark_postgres():
    """Test PostgreSQL SELECT queries."""
    conn = get_postgres_connection()
    cursor = conn.cursor()
    results = {}
    
    # Simple
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        cursor.execute(SQLQueries.SELECT_SIMPLE)
        cursor.fetchall()
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times)
    
    # Medium
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        cursor.execute(SQLQueries.SELECT_MEDIUM)
        cursor.fetchall()
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times)
    
    # Complex
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        cursor.execute(SQLQueries.SELECT_COMPLEX)
        cursor.fetchall()
        times.append((time.time() - start) * 1000)
    results['complex'] = mean(times)
    
    cursor.close()
    conn.close()
    return results


def benchmark_mysql():
    """Test MySQL SELECT queries."""
    conn = get_mysql_connection()
    cursor = conn.cursor()
    results = {}
    
    # Simple
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        cursor.execute(SQLQueries.SELECT_SIMPLE)
        cursor.fetchall()
        times.append((time.time() - start) * 1000)
    results['simple'] = mean(times)
    
    # Medium
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        cursor.execute(SQLQueries.SELECT_MEDIUM)
        cursor.fetchall()
        times.append((time.time() - start) * 1000)
    results['medium'] = mean(times)
    
    # Complex
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        cursor.execute(SQLQueries.SELECT_COMPLEX)
        cursor.fetchall()
        times.append((time.time() - start) * 1000)
    results['complex'] = mean(times)
    
    cursor.close()
    conn.close()
    return results


def benchmark_mongodb():
    """Test MongoDB SELECT queries (both variants)."""
    db = get_mongodb_database()
    results = {}
    
    # Simple A (exact fields)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        MongoDBQueries.select_simple_a(db)
        times.append((time.time() - start) * 1000)
    results['simple_a'] = mean(times)
    
    # Simple B (full document)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        MongoDBQueries.select_simple_b(db)
        times.append((time.time() - start) * 1000)
    results['simple_b'] = mean(times)
    
    # Medium A (exact fields)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        MongoDBQueries.select_medium_a(db)
        times.append((time.time() - start) * 1000)
    results['medium_a'] = mean(times)
    
    # Medium B (full document)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        MongoDBQueries.select_medium_b(db)
        times.append((time.time() - start) * 1000)
    results['medium_b'] = mean(times)
    
    # Complex A (exact fields)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        MongoDBQueries.select_complex_a(db)
        times.append((time.time() - start) * 1000)
    results['complex_a'] = mean(times)
    
    # Complex B (full document)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        MongoDBQueries.select_complex_b(db)
        times.append((time.time() - start) * 1000)
    results['complex_b'] = mean(times)
    
    return results


def benchmark_couchdb():
    """Test CouchDB SELECT queries (both variants)."""
    server = get_couchdb_server()
    content_db = server['content']
    users_db = server['users']
    results = {}
    
    # Simple A (exact fields)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        CouchDBQueries.select_simple_a(content_db)
        times.append((time.time() - start) * 1000)
    results['simple_a'] = mean(times)
    
    # Simple B (full document)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        CouchDBQueries.select_simple_b(content_db)
        times.append((time.time() - start) * 1000)
    results['simple_b'] = mean(times)
    
    # Medium A (exact fields)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        CouchDBQueries.select_medium_a(users_db)
        times.append((time.time() - start) * 1000)
    results['medium_a'] = mean(times)
    
    # Medium B (full document)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        CouchDBQueries.select_medium_b(users_db)
        times.append((time.time() - start) * 1000)
    results['medium_b'] = mean(times)
    
    # Complex A (exact fields)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        CouchDBQueries.select_complex_a(content_db)
        times.append((time.time() - start) * 1000)
    results['complex_a'] = mean(times)
    
    # Complex B (full document)
    times = []
    for _ in range(ITERATIONS):
        start = time.time()
        CouchDBQueries.select_complex_b(content_db)
        times.append((time.time() - start) * 1000)
    results['complex_b'] = mean(times)
    
    return results


if __name__ == "__main__":
    print("="*60)
    print("SELECT OPERATIONS BENCHMARK")
    print(f"Running {ITERATIONS} iterations per query")
    print("="*60)
    
    all_results = {}
    
    # PostgreSQL
    print("\n[1/4] Testing PostgreSQL...")
    all_results['PostgreSQL'] = benchmark_postgres()
    print(f"  Simple:  {all_results['PostgreSQL']['simple']:.2f} ms")
    print(f"  Medium:  {all_results['PostgreSQL']['medium']:.2f} ms")
    print(f"  Complex: {all_results['PostgreSQL']['complex']:.2f} ms")
    
    # MySQL
    print("\n[2/4] Testing MySQL...")
    all_results['MySQL'] = benchmark_mysql()
    print(f"  Simple:  {all_results['MySQL']['simple']:.2f} ms")
    print(f"  Medium:  {all_results['MySQL']['medium']:.2f} ms")
    print(f"  Complex: {all_results['MySQL']['complex']:.2f} ms")
    
    # MongoDB
    print("\n[3/4] Testing MongoDB...")
    all_results['MongoDB'] = benchmark_mongodb()
    print(f"  Simple A:  {all_results['MongoDB']['simple_a']:.2f} ms")
    print(f"  Simple B:  {all_results['MongoDB']['simple_b']:.2f} ms")
    print(f"  Medium A:  {all_results['MongoDB']['medium_a']:.2f} ms")
    print(f"  Medium B:  {all_results['MongoDB']['medium_b']:.2f} ms")
    print(f"  Complex A: {all_results['MongoDB']['complex_a']:.2f} ms")
    print(f"  Complex B: {all_results['MongoDB']['complex_b']:.2f} ms")
    
    # CouchDB
    print("\n[4/4] Testing CouchDB...")
    all_results['CouchDB'] = benchmark_couchdb()
    print(f"  Simple A:  {all_results['CouchDB']['simple_a']:.2f} ms")
    print(f"  Simple B:  {all_results['CouchDB']['simple_b']:.2f} ms")
    print(f"  Medium A:  {all_results['CouchDB']['medium_a']:.2f} ms")
    print(f"  Medium B:  {all_results['CouchDB']['medium_b']:.2f} ms")
    print(f"  Complex A: {all_results['CouchDB']['complex_a']:.2f} ms")
    print(f"  Complex B: {all_results['CouchDB']['complex_b']:.2f} ms")
    
    # Save to CSV
    with open('results/select_benchmark.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['database', 'simple', 'medium', 'complex', 'simple_a', 'simple_b', 
                        'medium_a', 'medium_b', 'complex_a', 'complex_b'])
        
        # SQL databases (only one variant)
        for db_name in ['PostgreSQL', 'MySQL']:
            writer.writerow([
                db_name,
                f"{all_results[db_name]['simple']:.2f}",
                f"{all_results[db_name]['medium']:.2f}",
                f"{all_results[db_name]['complex']:.2f}",
                '', '', '', '', '', ''  # Empty for A/B variants
            ])
        
        # NoSQL databases (both variants)
        for db_name in ['MongoDB', 'CouchDB']:
            writer.writerow([
                db_name,
                '', '', '',  # Empty for SQL-only columns
                f"{all_results[db_name]['simple_a']:.2f}",
                f"{all_results[db_name]['simple_b']:.2f}",
                f"{all_results[db_name]['medium_a']:.2f}",
                f"{all_results[db_name]['medium_b']:.2f}",
                f"{all_results[db_name]['complex_a']:.2f}",
                f"{all_results[db_name]['complex_b']:.2f}"
            ])
    
    print("\n" + "="*60)
    print("Results saved to results/select_benchmark.csv")
    print("="*60)