"""
Query definitions for benchmark tests.
All queries return logically equivalent data across SQL and NoSQL databases.
"""


class SQLQueries:
    """SQL queries for PostgreSQL and MySQL."""
    
    # ========================================
    # SELECT QUERIES
    # ========================================
    
    SELECT_SIMPLE = """
        SELECT content_id, title, rating, director
        FROM content
        WHERE rating > 8.0
        LIMIT 100;
    """
    
    SELECT_MEDIUM = """
        SELECT 
            u.user_id,
            u.username, 
            u.email, 
            g.genre_name, 
            u.subscription_type
        FROM users u
        JOIN genres g ON u.preferred_genre_id = g.genre_id
        WHERE u.subscription_type = 'premium'
        LIMIT 100;
    """
    
    SELECT_COMPLEX = """
        SELECT 
            c.content_id,
            c.title, 
            s.studio_name, 
            g.genre_name,
            COUNT(DISTINCT a.actor_id) as actor_count,
            COUNT(r.review_id) as review_count
        FROM content c
        JOIN studios s ON c.studio_id = s.studio_id
        JOIN genres g ON c.genre_id = g.genre_id
        LEFT JOIN content_actors ca ON c.content_id = ca.content_id
        LEFT JOIN actors a ON ca.actor_id = a.actor_id
        LEFT JOIN reviews r ON c.content_id = r.content_id
        WHERE c.rating > 7.0
        GROUP BY c.content_id, c.title, s.studio_name, g.genre_name
        LIMIT 100;
    """
    
    # ========================================
    # INSERT QUERIES
    # ========================================
    
    # SIMPLE - Single table insert
    INSERT_SIMPLE = """
        INSERT INTO content (title, content_type, studio_id, genre_id, release_year, 
                            duration_minutes, rating, description, director, country, language)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    """
    
    # MEDIUM - Insert user + watch_history
    # PostgreSQL version (single query with CTE)
    INSERT_MEDIUM_POSTGRES = """
    WITH new_user AS (
        INSERT INTO users (username, email, first_name, last_name, date_of_birth, 
                          country, subscription_type, subscription_start, preferred_genre_id, total_watch_hours)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING user_id
    )
    INSERT INTO watch_history (user_id, content_id, watch_date, watch_duration_minutes, is_completed)
    SELECT user_id, %s, %s, %s, %s FROM new_user;
    """
    
    # MySQL version (will be executed in transaction in benchmark code)
    INSERT_MEDIUM_MYSQL_USER = """
        INSERT INTO users (username, email, first_name, last_name, date_of_birth, 
                          country, subscription_type, subscription_start, preferred_genre_id, total_watch_hours)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    """
    
    INSERT_MEDIUM_MYSQL_WATCH = """
        INSERT INTO watch_history (user_id, content_id, watch_date, watch_duration_minutes, is_completed)
        VALUES (LAST_INSERT_ID(), %s, %s, %s, %s);
    """
    
    # COMPLEX - Insert content + actors + reviews
    # PostgreSQL version (single query with CTE)
    INSERT_COMPLEX_POSTGRES = """
        WITH new_content AS (
            INSERT INTO content (title, content_type, studio_id, genre_id, release_year, 
                                duration_minutes, rating, description, director, country, language)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING content_id
        ),
        new_actors AS (
            INSERT INTO content_actors (content_id, actor_id, role_name)
            SELECT content_id, %s, %s FROM new_content
            UNION ALL
            SELECT content_id, %s, %s FROM new_content
            UNION ALL
            SELECT content_id, %s, %s FROM new_content
            RETURNING content_id
        )
        INSERT INTO reviews (content_id, user_id, rating, review_text, review_date)
        SELECT content_id, %s, %s, %s, %s FROM new_content
        UNION ALL
        SELECT content_id, %s, %s, %s, %s FROM new_content;
    """
    
    # MySQL version (will be executed in transaction in benchmark code)
    INSERT_COMPLEX_MYSQL_CONTENT = """
        INSERT INTO content (title, content_type, studio_id, genre_id, release_year, 
                            duration_minutes, rating, description, director, country, language)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    """
    
    INSERT_COMPLEX_MYSQL_ACTORS = """
        INSERT INTO content_actors (content_id, actor_id, role_name) VALUES
        (LAST_INSERT_ID(), %s, %s),
        (LAST_INSERT_ID(), %s, %s),
        (LAST_INSERT_ID(), %s, %s);
    """
    
    INSERT_COMPLEX_MYSQL_REVIEWS = """
        INSERT INTO reviews (content_id, user_id, rating, review_text, review_date) VALUES
        (LAST_INSERT_ID(), %s, %s, %s, %s),
        (LAST_INSERT_ID(), %s, %s, %s, %s);
    """

    UPDATE_SIMPLE = """
        UPDATE content
        SET rating = %s
        WHERE content_id = %s;
    """
    
    # MEDIUM - User completes watching content
    # Scenario: User finishes watching a movie, update watch_history + total_watch_hours
    # PostgreSQL version (single transaction with CTE)
    UPDATE_MEDIUM_POSTGRES = """
        WITH updated_history AS (
            UPDATE watch_history
            SET is_completed = %s, watch_duration_minutes = %s
            WHERE user_id = %s AND content_id = %s
            RETURNING user_id
        )
        UPDATE users
        SET total_watch_hours = total_watch_hours + %s
        WHERE user_id = (SELECT user_id FROM updated_history);
    """
    
    # MySQL version (separate statements in transaction)
    UPDATE_MEDIUM_MYSQL_WATCH = """
        UPDATE watch_history
        SET is_completed = %s, watch_duration_minutes = %s
        WHERE user_id = %s AND content_id = %s;
    """
    
    UPDATE_MEDIUM_MYSQL_USER = """
        UPDATE users
        SET total_watch_hours = total_watch_hours + %s
        WHERE user_id = %s;
    """
    
    # COMPLEX - User updates their review and system recalculates content rating
    # Scenario: User edits their review rating, system updates average rating of content
    # PostgreSQL version (single transaction with CTE and subquery)
    UPDATE_COMPLEX_POSTGRES = """
        WITH updated_review AS (
            UPDATE reviews
            SET rating = %s, review_text = %s
            WHERE user_id = %s AND content_id = %s
            RETURNING content_id
        )
        UPDATE content
        SET rating = (
            SELECT ROUND(AVG(rating)::numeric, 1)
            FROM reviews
            WHERE content_id = (SELECT content_id FROM updated_review)
        )
        WHERE content_id = (SELECT content_id FROM updated_review);
    """
    
    # MySQL version (separate statements in transaction)
    UPDATE_COMPLEX_MYSQL_REVIEW = """
        UPDATE reviews
        SET rating = %s, review_text = %s
        WHERE user_id = %s AND content_id = %s;
    """
    
    UPDATE_COMPLEX_MYSQL_CONTENT = """
        UPDATE content
        SET rating = (
            SELECT ROUND(AVG(rating), 1)
            FROM reviews
            WHERE content_id = %s
        )
        WHERE content_id = %s;
    """

    DELETE_SIMPLE = """
        DELETE FROM watch_history
        WHERE user_id = %s AND content_id = %s;
    """
    
    # MEDIUM - Delete all data for removed content (content removed from platform)
    # Scenario: Content is removed from platform, delete all associated watch_history and reviews
    # PostgreSQL/MySQL (2 tables)
    DELETE_MEDIUM_WATCH = """
        DELETE FROM watch_history
        WHERE content_id = %s;
    """
    
    DELETE_MEDIUM_REVIEWS = """
        DELETE FROM reviews
        WHERE content_id = %s;
    """
    
    # COMPLEX - Delete user account (GDPR compliance - cascade delete all user data)
    # Scenario: User closes account, remove all their data from system
    DELETE_COMPLEX_REVIEWS = """
        DELETE FROM reviews
        WHERE user_id = %s;
    """
    
    DELETE_COMPLEX_WATCH = """
        DELETE FROM watch_history
        WHERE user_id = %s;
    """
    
    DELETE_COMPLEX_USER = """
        DELETE FROM users
        WHERE user_id = %s;
    """


class MongoDBQueries:
    """MongoDB queries and operations."""
    
    # ========================================
    # SELECT QUERIES - Variant A (exact fields)
    # ========================================
    
    @staticmethod
    def select_simple_a(db):
        """Simple query - exact fields matching SQL output."""
        return list(db.content.find(
            {"rating": {"$gt": 8.0}},
            {"_id": 0, "content_id": 1, "title": 1, "rating": 1, "director": 1}
        ).limit(100))
    
    @staticmethod
    def select_medium_a(db):
        """Medium query - exact fields matching SQL output."""
        return list(db.users.find(
            {"subscription_type": "premium"},
            {
                "_id": 0, 
                "user_id": 1,
                "username": 1, 
                "email": 1, 
                "preferred_genre.genre_name": 1, 
                "subscription_type": 1
            }
        ).limit(100))
    
    @staticmethod
    def select_complex_a(db):
        """Complex query with aggregation - exact fields matching SQL output."""
        return list(db.content.aggregate([
            {"$match": {"rating": {"$gt": 7.0}}},
            {"$project": {
                "_id": 0,
                "content_id": 1,
                "title": 1,
                "studio_name": "$studio.studio_name",
                "genre_name": "$genre.genre_name",
                "actor_count": {"$size": {"$ifNull": ["$actors", []]}},
                "review_count": {"$size": {"$ifNull": ["$reviews", []]}}
            }},
            {"$limit": 100}
        ]))
    
    # ========================================
    # SELECT QUERIES - Variant B (full document)
    # ========================================
    
    @staticmethod
    def select_simple_b(db):
        """Simple query - return full document."""
        return list(db.content.find(
            {"rating": {"$gt": 8.0}}
        ).limit(100))
    
    @staticmethod
    def select_medium_b(db):
        """Medium query - return full document."""
        return list(db.users.find(
            {"subscription_type": "premium"}
        ).limit(100))
    
    @staticmethod
    def select_complex_b(db):
        """Complex query - return full document with computed fields."""
        return list(db.content.aggregate([
            {"$match": {"rating": {"$gt": 7.0}}},
            {"$addFields": {
                "actor_count": {"$size": {"$ifNull": ["$actors", []]}},
                "review_count": {"$size": {"$ifNull": ["$reviews", []]}}
            }},
            {"$limit": 100}
        ]))
    
    # ========================================
    # INSERT QUERIES
    # ========================================
    
    @staticmethod
    def insert_simple(db, data):
        """Insert single content document (same logical data as SQL SIMPLE)."""
        return db.content.insert_one(data)
    
    @staticmethod
    def insert_medium(db, data):
        """Insert user with embedded watch_history (same logical data as SQL MEDIUM)."""
        return db.users.insert_one(data)
    
    @staticmethod
    def insert_complex(db, data):
        """Insert content with embedded studio, genre, actors, reviews (same logical data as SQL COMPLEX)."""
        return db.content.insert_one(data)
    
    @staticmethod
    def update_simple(db, content_id, new_rating):
        """
        SIMPLE - Update content rating.
        Scenario: Admin corrects content rating after removing spam reviews.
        """
        return db.content.update_one(
            {"content_id": content_id},
            {"$set": {"rating": new_rating}}
        )
    
    @staticmethod
    def update_medium(db, user_id, content_id, is_completed, watch_duration, hours_to_add):
        """
        MEDIUM - User completes watching content.
        Scenario: User finishes watching a movie, update embedded watch_history + total_watch_hours.
        Uses positional operator $ to update specific array element.
        """
        return db.users.update_one(
            {
                "user_id": user_id,
                "watch_history.content_id": content_id
            },
            {
                "$set": {
                    "watch_history.$.is_completed": is_completed,
                    "watch_history.$.watch_duration_minutes": watch_duration
                },
                "$inc": {"total_watch_hours": hours_to_add}
            }
        )
    
    @staticmethod
    def update_complex(db, user_id, content_id, new_rating, new_review_text):
        """
        COMPLEX - User updates their review and system recalculates content rating.
        Scenario: User edits their review, system updates average rating.
        Requires 2 operations:
        1. Update specific review in embedded array
        2. Recalculate average rating from all reviews
        """
        # Step 1: Update the user's review in the embedded reviews array
        db.content.update_one(
            {
                "content_id": content_id,
                "reviews.user_id": user_id
            },
            {
                "$set": {
                    "reviews.$.rating": new_rating,
                    "reviews.$.review_text": new_review_text
                }
            }
        )
        
        # Step 2: Recalculate average rating from all reviews
        # Using aggregation pipeline update (MongoDB 4.2+)
        return db.content.update_one(
            {"content_id": content_id},
            [
                {
                    "$set": {
                        "rating": {
                            "$round": [
                                {
                                    "$cond": {
                                        "if": {"$gt": [{"$size": {"$ifNull": ["$reviews", []]}}, 0]},
                                        "then": {"$avg": "$reviews.rating"},
                                        "else": 0
                                    }
                                },
                                1  # Round to 1 decimal place
                            ]
                        }
                    }
                }
            ]
        )
    
    @staticmethod
    def delete_simple(db, user_id, content_id):
        """
        SIMPLE - Delete single watch_history entry.
        Scenario: User removes single viewing history entry.
        Note: Uses $pull to remove from embedded array (UPDATE operation, but logically DELETE).
        """
        return db.users.update_one(
            {
                "user_id": user_id,
                "watch_history.content_id": content_id
            },
            {"$pull": {"watch_history": {"content_id": content_id}}}
        )
    
    @staticmethod
    def delete_medium(db, content_id):
        """
        MEDIUM - Delete all data for removed content.
        Scenario: Content removed from platform, delete all watch_history and reviews.
        Steps:
        1. Remove all watch_history entries for this content (from users collection)
        2. Remove all reviews for this content (from content collection)
        """
        # Remove watch_history entries from all users
        db.users.update_many(
            {"watch_history.content_id": content_id},
            {"$pull": {"watch_history": {"content_id": content_id}}}
        )
        
        # Remove all reviews from content document
        return db.content.update_one(
            {"content_id": content_id},
            {"$set": {"reviews": []}}
        )
    
    @staticmethod
    def delete_complex(db, user_id):
        """
        COMPLEX - Delete user account (GDPR compliance).
        Scenario: User closes account, remove all their data.
        Steps:
        1. Remove user's reviews from all content documents
        2. Delete user document (watch_history is embedded, so auto-deleted)
        """
        # Remove all user's reviews from content documents
        db.content.update_many(
            {"reviews.user_id": user_id},
            {"$pull": {"reviews": {"user_id": user_id}}}
        )
        
        # Delete user document (includes embedded watch_history)
        return db.users.delete_one({"user_id": user_id})


class CouchDBQueries:
    """CouchDB queries and operations."""
    
    # ========================================
    # SELECT QUERIES - Variant A (exact fields)
    # ========================================
    
    @staticmethod
    def select_simple_a(db):
        """Simple query - exact fields matching SQL output."""
        return list(db.find({
            "selector": {"rating": {"$gt": 8.0}},
            "fields": ["content_id", "title", "rating", "director"],
            "limit": 100
        }))
    
    @staticmethod
    def select_medium_a(db):
        """Medium query - exact fields matching SQL output."""
        return list(db.find({
            "selector": {"subscription_type": "premium"},
            "fields": ["user_id", "username", "email", "preferred_genre", "subscription_type"],
            "limit": 100
        }))
    
    @staticmethod
    def select_complex_a(db):
        """Complex query - exact fields with manual counting."""
        docs = list(db.find({
            "selector": {"rating": {"$gt": 7.0}},
            "fields": ["content_id", "title", "studio", "genre", "actors", "reviews"],
            "limit": 100
        }))
        
        # Manual field extraction and counting (CouchDB limitation)
        result = []
        for doc in docs:
            result.append({
                "content_id": doc.get("content_id"),
                "title": doc.get("title"),
                "studio_name": doc.get("studio", {}).get("studio_name"),
                "genre_name": doc.get("genre", {}).get("genre_name"),
                "actor_count": len(doc.get("actors", [])),
                "review_count": len(doc.get("reviews", []))
            })
        return result
    
    # ========================================
    # SELECT QUERIES - Variant B (full document)
    # ========================================
    
    @staticmethod
    def select_simple_b(db):
        """Simple query - return full document."""
        return list(db.find({
            "selector": {"rating": {"$gt": 8.0}},
            "limit": 100
        }))
    
    @staticmethod
    def select_medium_b(db):
        """Medium query - return full document."""
        return list(db.find({
            "selector": {"subscription_type": "premium"},
            "limit": 100
        }))
    
    @staticmethod
    def select_complex_b(db):
        """Complex query - return full document with computed fields."""
        docs = list(db.find({
            "selector": {"rating": {"$gt": 7.0}},
            "limit": 100
        }))
        
        # Add computed fields to each document
        for doc in docs:
            doc["actor_count"] = len(doc.get("actors", []))
            doc["review_count"] = len(doc.get("reviews", []))
        
        return docs
    
    # ========================================
    # INSERT QUERIES
    # ========================================
    
    @staticmethod
    def insert_simple(db, data):
        """Insert single content document (same logical data as SQL SIMPLE)."""
        doc_id, _ = db.save(data)
        return doc_id
    
    @staticmethod
    def insert_medium(db, data):
        """Insert user with embedded watch_history (same logical data as SQL MEDIUM)."""
        doc_id, _ = db.save(data)
        return doc_id
    
    @staticmethod
    def insert_complex(db, data):
        """Insert content with embedded studio, genre, actors, reviews (same logical data as SQL COMPLEX)."""
        doc_id, _ = db.save(data)
        return doc_id
    
    @staticmethod
    def update_simple(db, content_id, new_rating):
        """
        SIMPLE - Update content rating.
        Scenario: Admin corrects content rating after removing spam reviews.
        """
        docs = list(db.find({"selector": {"content_id": content_id}, "limit": 1}))
        if docs:
            doc = docs[0]
            doc['rating'] = new_rating
            doc_id, _ = db.save(doc)
            return doc_id
        return None
    
    @staticmethod
    def update_medium(db, user_id, content_id, is_completed, watch_duration, hours_to_add):
        """
        MEDIUM - User completes watching content.
        Scenario: User finishes watching a movie, update embedded watch_history + total_watch_hours.
        """
        docs = list(db.find({"selector": {"user_id": user_id}, "limit": 1}))
        if docs:
            doc = docs[0]
            
            # Update total watch hours
            doc['total_watch_hours'] = doc.get('total_watch_hours', 0) + hours_to_add
            
            # Update specific watch_history item
            if 'watch_history' in doc:
                for watch_item in doc['watch_history']:
                    if watch_item.get('content_id') == content_id:
                        watch_item['is_completed'] = is_completed
                        watch_item['watch_duration_minutes'] = watch_duration
                        break
            
            doc_id, _ = db.save(doc)
            return doc_id
        return None
    
    @staticmethod
    def update_complex(content_db, user_id, content_id, new_rating, new_review_text):
        """
        COMPLEX - User updates their review and system recalculates content rating.
        Scenario: User edits their review, system updates average rating.
        """
        docs = list(content_db.find({"selector": {"content_id": content_id}, "limit": 1}))
        if docs:
            doc = docs[0]
            
            # Update specific user's review
            if 'reviews' in doc:
                for review in doc['reviews']:
                    if review.get('user_id') == user_id:
                        review['rating'] = new_rating
                        review['review_text'] = new_review_text
                        break
                
                # Recalculate average rating from all reviews
                ratings = [r['rating'] for r in doc['reviews'] if 'rating' in r]
                if ratings:
                    doc['rating'] = round(sum(ratings) / len(ratings), 1)
            
            doc_id, _ = content_db.save(doc)
            return doc_id
        return None
    
    @staticmethod
    def delete_simple(users_db, user_id, content_id):
        """
        SIMPLE - Delete single watch_history entry.
        Scenario: User removes single viewing history entry.
        """
        docs = list(users_db.find({"selector": {"user_id": user_id}, "limit": 1}))
        if docs:
            doc = docs[0]
            
            # Remove specific watch_history entry
            if 'watch_history' in doc:
                doc['watch_history'] = [
                    w for w in doc['watch_history'] 
                    if w.get('content_id') != content_id
                ]
            
            doc_id, _ = users_db.save(doc)
            return doc_id
        return None
    
    @staticmethod
    def delete_medium(content_db, users_db, content_id):
        """
        MEDIUM - Delete all data for removed content.
        Scenario: Content removed from platform, delete all watch_history and reviews.
        """
        # Remove watch_history from all users
        users_with_history = users_db.find({
            "selector": {"watch_history": {"$elemMatch": {"content_id": content_id}}}
        })
        
        for user_doc in users_with_history:
            if 'watch_history' in user_doc:
                user_doc['watch_history'] = [
                    w for w in user_doc['watch_history']
                    if w.get('content_id') != content_id
                ]
                users_db.save(user_doc)
        
        # Remove all reviews from content
        content_docs = list(content_db.find({"selector": {"content_id": content_id}, "limit": 1}))
        if content_docs:
            content_doc = content_docs[0]
            content_doc['reviews'] = []
            content_db.save(content_doc)
            return True
        return False
    
    @staticmethod
    def delete_complex(content_db, users_db, user_id):
        """
        COMPLEX - Delete user account (GDPR compliance).
        Scenario: User closes account, remove all their data.
        """
        # Remove user's reviews from all content documents
        content_with_reviews = content_db.find({
            "selector": {"reviews": {"$elemMatch": {"user_id": user_id}}}
        })
        
        for content_doc in content_with_reviews:
            if 'reviews' in content_doc:
                content_doc['reviews'] = [
                    r for r in content_doc['reviews']
                    if r.get('user_id') != user_id
                ]
                content_db.save(content_doc)
        
        # Delete user document (includes embedded watch_history)
        user_docs = list(users_db.find({"selector": {"user_id": user_id}, "limit": 1}))
        if user_docs:
            users_db.delete(user_docs[0])
            return True
        return False
