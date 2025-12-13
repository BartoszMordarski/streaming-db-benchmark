CREATE TABLE genres (
    genre_id SERIAL PRIMARY KEY,
    genre_name VARCHAR(50) NOT NULL UNIQUE,
    description TEXT,
    popularity_score INTEGER DEFAULT 50 CHECK (popularity_score >= 0 AND popularity_score <= 100)
);

CREATE TABLE studios (
    studio_id SERIAL PRIMARY KEY,
    studio_name VARCHAR(150) NOT NULL,
    country VARCHAR(50),
    year_founded INTEGER,
    description TEXT
);

CREATE TABLE content (
    content_id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    content_type VARCHAR(20) NOT NULL CHECK (content_type IN ('movie', 'series')),
    studio_id INTEGER REFERENCES studios(studio_id),
    genre_id INTEGER REFERENCES genres(genre_id),
    release_year INTEGER,
    duration_minutes INTEGER,
    rating DECIMAL(3,1) CHECK (rating >= 0 AND rating <= 10),
    description TEXT,
    director VARCHAR(100),
    country VARCHAR(50),
    language VARCHAR(50),
    view_count INTEGER DEFAULT 0
);

CREATE TABLE actors (
    actor_id SERIAL PRIMARY KEY,
    actor_name VARCHAR(150) NOT NULL,
    birth_year INTEGER,
    nationality VARCHAR(50)
);

CREATE TABLE content_actors (
    content_id INTEGER REFERENCES content(content_id) ON DELETE CASCADE,
    actor_id INTEGER REFERENCES actors(actor_id) ON DELETE CASCADE,
    role_name VARCHAR(100),
    PRIMARY KEY (content_id, actor_id)
);

CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    date_of_birth DATE,
    country VARCHAR(50),
    subscription_type VARCHAR(20) CHECK (subscription_type IN ('basic', 'standard', 'premium')),
    subscription_start DATE DEFAULT CURRENT_DATE,
    preferred_genre_id INTEGER REFERENCES genres(genre_id),
    total_watch_hours DECIMAL(10,2) DEFAULT 0
);


CREATE TABLE watch_history (
    watch_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    content_id INTEGER REFERENCES content(content_id) ON DELETE CASCADE,
    watch_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    watch_duration_minutes INTEGER,
    is_completed BOOLEAN DEFAULT FALSE,
    device_type VARCHAR(20) CHECK (device_type IN ('mobile', 'tablet', 'desktop', 'smart_tv'))
);


CREATE TABLE reviews (
    review_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    content_id INTEGER REFERENCES content(content_id) ON DELETE CASCADE,
    rating INTEGER CHECK (rating >= 1 AND rating <= 10),
    review_text TEXT,
    review_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    helpful_count INTEGER DEFAULT 0,
    UNIQUE(user_id, content_id)
);


CREATE INDEX idx_content_genre ON content(genre_id);
CREATE INDEX idx_content_studio ON content(studio_id);
CREATE INDEX idx_content_rating ON content(rating);
CREATE INDEX idx_content_year ON content(release_year);
CREATE INDEX idx_content_type ON content(content_type);

CREATE INDEX idx_actors_nationality ON actors(nationality);

CREATE INDEX idx_cast_content ON content_actors(content_id);
CREATE INDEX idx_cast_actor ON content_actors(actor_id);

CREATE INDEX idx_users_subscription ON users(subscription_type);
CREATE INDEX idx_users_country ON users(country);
CREATE INDEX idx_users_genre ON users(preferred_genre_id);

CREATE INDEX idx_watch_user ON watch_history(user_id);
CREATE INDEX idx_watch_content ON watch_history(content_id);
CREATE INDEX idx_watch_date ON watch_history(watch_date);
CREATE INDEX idx_watch_device ON watch_history(device_type);
CREATE INDEX idx_watch_completed ON watch_history(is_completed);

CREATE INDEX idx_reviews_content ON reviews(content_id);
CREATE INDEX idx_reviews_user ON reviews(user_id);
CREATE INDEX idx_reviews_rating ON reviews(rating);
CREATE INDEX idx_reviews_date ON reviews(review_date);