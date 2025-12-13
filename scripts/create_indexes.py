"""
Create indexes for MongoDB and CouchDB to optimize DELETE operations.
Run this BEFORE benchmarks to ensure optimal performance.

Usage:
    python create_indexes.py
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database import get_mongodb_database, get_couchdb_server


def create_mongodb_indexes():
    """Create all necessary indexes for efficient DELETE operations in MongoDB."""
    print("\n" + "="*60)
    print("CREATING MONGODB INDEXES")
    print("="*60)
    
    db = get_mongodb_database()
    
    # Get existing indexes
    existing_users_indexes = [idx['name'] for idx in db.users.list_indexes()]
    existing_content_indexes = [idx['name'] for idx in db.content.list_indexes()]
    
    # ========================================
    # USERS COLLECTION
    # ========================================
    print("\n[1/4] Users collection indexes...")
    
    # Primary lookup index
    if "idx_user_id" in existing_users_indexes:
        print("  ⊙ user_id (already exists)")
    else:
        try:
            db.users.create_index([("user_id", 1)], name="idx_user_id")
            print("  ✓ user_id (created)")
        except Exception as e:
            print(f"  ⚠ user_id (error: {e})")
    
    # For DELETE MEDIUM: Remove watch_history by content_id across all users
    if "idx_watch_history_content_id" in existing_users_indexes:
        print("  ⊙ watch_history.content_id (already exists)")
    else:
        try:
            db.users.create_index([("watch_history.content_id", 1)], name="idx_watch_history_content_id")
            print("  ✓ watch_history.content_id (created)")
        except Exception as e:
            print(f"  ⚠ watch_history.content_id (error: {e})")
    
    # Compound index for DELETE SIMPLE
    if "idx_user_watch_content" in existing_users_indexes:
        print("  ⊙ user_id + watch_history.content_id (already exists)")
    else:
        try:
            db.users.create_index(
                [("user_id", 1), ("watch_history.content_id", 1)],
                name="idx_user_watch_content"
            )
            print("  ✓ user_id + watch_history.content_id (created)")
        except Exception as e:
            print(f"  ⚠ user_id + watch_history.content_id (error: {e})")
    
    # ========================================
    # CONTENT COLLECTION
    # ========================================
    print("\n[2/4] Content collection indexes...")
    
    # Primary lookup index
    if "idx_content_id" in existing_content_indexes:
        print("  ⊙ content_id (already exists)")
    else:
        try:
            db.content.create_index([("content_id", 1)], name="idx_content_id")
            print("  ✓ content_id (created)")
        except Exception as e:
            print(f"  ⚠ content_id (error: {e})")
    
    # For DELETE COMPLEX: Remove reviews by user_id across all content
    if "idx_reviews_user_id" in existing_content_indexes:
        print("  ⊙ reviews.user_id (already exists)")
    else:
        try:
            db.content.create_index([("reviews.user_id", 1)], name="idx_reviews_user_id")
            print("  ✓ reviews.user_id (created)")
        except Exception as e:
            print(f"  ⚠ reviews.user_id (error: {e})")
    
    # Compound index for better review lookups
    if "idx_content_reviews_user" in existing_content_indexes:
        print("  ⊙ content_id + reviews.user_id (already exists)")
    else:
        try:
            db.content.create_index(
                [("content_id", 1), ("reviews.user_id", 1)],
                name="idx_content_reviews_user"
            )
            print("  ✓ content_id + reviews.user_id (created)")
        except Exception as e:
            print(f"  ⚠ content_id + reviews.user_id (error: {e})")
    
    # ========================================
    # LIST ALL INDEXES
    # ========================================
    print("\n[3/4] Listing all indexes on users collection:")
    for idx in db.users.list_indexes():
        print(f"      {idx['name']}: {idx['key']}")
    
    print("\n[4/4] Listing all indexes on content collection:")
    for idx in db.content.list_indexes():
        print(f"      {idx['name']}: {idx['key']}")
    
    print("\n" + "="*60)
    print("✓ MongoDB indexes processed successfully!")
    print("\nLegend: ✓ created | ⊙ already exists | ⚠ error")
    print("\n💡 These multikey indexes enable efficient queries like:")
    print("   • db.users.update_many({'watch_history.content_id': X}, ...)")
    print("   • db.content.update_many({'reviews.user_id': Y}, ...)")
    print("   • Without indexes: FULL COLLECTION SCAN (very slow!)")
    print("   • With indexes: Index lookup (fast!)")
    print("="*60)


def create_couchdb_indexes():
    """Create indexes for CouchDB with explanation of limitations."""
    print("\n" + "="*60)
    print("CREATING COUCHDB INDEXES")
    print("="*60)
    
    server = get_couchdb_server()
    content_db = server['content']
    users_db = server['users']
    
    # ========================================
    # USERS DATABASE
    # ========================================
    print("\n[1/2] Users database indexes...")
    
    # Primary lookup index
    try:
        users_db.index(design='idx_user_id', fields=['user_id'])
        print("  ✓ user_id (created)")
    except Exception as e:
        if "already exists" in str(e).lower() or "conflict" in str(e).lower():
            print("  ⊙ user_id (already exists)")
        else:
            print(f"  ⚠ user_id (error: {e})")
    
    # Note: CouchDB cannot efficiently index nested arrays
    print("  ⚠️  watch_history.content_id - CAN'T INDEX (nested array limitation)")
    
    # ========================================
    # CONTENT DATABASE
    # ========================================
    print("\n[2/2] Content database indexes...")
    
    # Primary lookup index
    try:
        content_db.index(design='idx_content_id', fields=['content_id'])
        print("  ✓ content_id (created)")
    except Exception as e:
        if "already exists" in str(e).lower() or "conflict" in str(e).lower():
            print("  ⊙ content_id (already exists)")
        else:
            print(f"  ⚠ content_id (error: {e})")
    
    # Note: CouchDB cannot efficiently index nested arrays
    print("  ⚠️  reviews.user_id - CAN'T INDEX (nested array limitation)")
    
    # ========================================
    # EXPLANATION
    # ========================================
    print("\n" + "="*60)
    print("✓ CouchDB indexes processed successfully!")
    print("\nLegend: ✓ created | ⊙ already exists | ⚠ error")
    print("\n⚠️  COUCHDB ARCHITECTURAL LIMITATIONS:")
    print("="*60)
    print("\nProblem: CouchDB cannot efficiently query nested arrays with $elemMatch")
    print("\nQueries that will perform FULL COLLECTION SCAN:")
    print("  • {'watch_history': {'$elemMatch': {'content_id': X}}}")
    print("  • {'reviews': {'$elemMatch': {'user_id': Y}}}")
    print("\nEven with indexes on top-level fields, these queries will be slow.")
    print("\n💡 WORKAROUNDS:")
    print("  1. Query by document ID first (user_id/content_id)")
    print("  2. Denormalize data (separate databases for watch_history/reviews)")
    print("  3. Use CouchDB Views (map/reduce) for complex queries")
    print("  4. Accept slower performance for these operations")
    print("\n📊 EXPECTED BENCHMARK RESULTS:")
    print("  • DELETE SIMPLE: ~5-15ms (uses user_id index - fast)")
    print("  • DELETE MEDIUM: ~50-150ms (full scan - slow)")
    print("  • DELETE COMPLEX: ~50-150ms (full scan - slow)")
    print("\nThis is a fundamental trade-off in document database design.")
    print("="*60)


def main():
    """Create all indexes for both databases."""
    print("\n" + "="*70)
    print(" " * 15 + "DATABASE INDEX CREATION TOOL")
    print("="*70)
    print("\nThis script will create indexes for:")
    print("  • MongoDB - Full multikey index support")
    print("  • CouchDB - Limited index support (architectural constraints)")
    print("\n⚡ Run this BEFORE running DELETE benchmarks for optimal performance!")
    print("="*70)
    
    mongodb_success = False
    couchdb_success = False
    
    # Create MongoDB indexes
    try:
        create_mongodb_indexes()
        mongodb_success = True
    except Exception as e:
        print("\n" + "="*60)
        print("❌ ERROR CREATING MONGODB INDEXES")
        print("="*60)
        print(f"Error: {e}")
        print("\nContinuing with CouchDB...")
        print("="*60)
    
    # Create CouchDB indexes
    try:
        create_couchdb_indexes()
        couchdb_success = True
    except Exception as e:
        print("\n" + "="*60)
        print("❌ ERROR CREATING COUCHDB INDEXES")
        print("="*60)
        print(f"Error: {e}")
        print("="*60)
    
    # Final summary
    print("\n" + "="*70)
    if mongodb_success and couchdb_success:
        print("✅ INDEX CREATION COMPLETE!")
    elif mongodb_success or couchdb_success:
        print("⚠️  PARTIAL INDEX CREATION")
    else:
        print("❌ INDEX CREATION FAILED")
    print("="*70)
    
    print("\n📋 SUMMARY:")
    if mongodb_success:
        print("  ✓ MongoDB: Indexes processed (check output above)")
    else:
        print("  ✗ MongoDB: Failed to create indexes")
    
    if couchdb_success:
        print("  ✓ CouchDB: Indexes processed (check output above)")
    else:
        print("  ✗ CouchDB: Failed to create indexes")
    
    if mongodb_success or couchdb_success:
        print("\n🚀 You can now run DELETE benchmarks:")
        print("   python benchmarks/benchmark_delete.py")
        
        if mongodb_success:
            print("\n📊 MongoDB DELETE operations will be significantly faster with indexes.")
        if couchdb_success:
            print("📊 CouchDB DELETE MEDIUM/COMPLEX will still be slower (architectural limit).")
    else:
        print("\n❌ Please fix the errors above before running benchmarks.")
        print("\nCommon issues:")
        print("  • MongoDB/CouchDB not running")
        print("  • Incorrect connection settings in config/database.py")
        print("  • Network/firewall issues")
    
    print("="*70 + "\n")
    
    if not (mongodb_success or couchdb_success):
        raise Exception("Failed to create indexes for both databases")


if __name__ == "__main__":
    main()