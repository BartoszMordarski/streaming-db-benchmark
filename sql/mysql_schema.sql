CREATE TABLE genres (
    genre_id INT AUTO_INCREMENT PRIMARY KEY,
    genre_name VARCHAR(50) NOT NULL UNIQUE,
    description TEXT,
    popularity_score INT DEFAULT 50,
    CHECK (popularity_score >= 0 AND popularity_score <= 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE studios (
    studio_id INT AUTO_INCREMENT PRIMARY KEY,
    studio_name VARCHAR(150) NOT NULL,
    country VARCHAR(50),
    year_founded INT,
    description TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE content (
    content_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    content_type VARCHAR(20) NOT NULL,
    studio_id INT,
    genre_id INT,
    release_year INT,
    duration_minutes INT,
    rating DECIMAL(3,1),
    description TEXT,
    director VARCHAR(100),
    country VARCHAR(50),
    language VARCHAR(50),
    view_count INT DEFAULT 0,
    CHECK (content_type IN ('movie', 'series')),
    CHECK (rating >= 0 AND rating <= 10),
    FOREIGN KEY (studio_id) REFERENCES studios(studio_id),
    FOREIGN KEY (genre_id) REFERENCES genres(genre_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE actors (
    actor_id INT AUTO_INCREMENT PRIMARY KEY,
    actor_name VARCHAR(150) NOT NULL,
    birth_year INT,
    nationality VARCHAR(50)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE content_actors (
    content_id INT,
    actor_id INT,
    role_name VARCHAR(100),
    PRIMARY KEY (content_id, actor_id),
    FOREIGN KEY (content_id) REFERENCES content(content_id) ON DELETE CASCADE,
    FOREIGN KEY (actor_id) REFERENCES actors(actor_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    date_of_birth DATE,
    country VARCHAR(50),
    subscription_type VARCHAR(20),
    subscription_start DATE DEFAULT (CURDATE()),
    preferred_genre_id INT,
    total_watch_hours DECIMAL(10,2) DEFAULT 0,
    CHECK (subscription_type IN ('basic', 'standard', 'premium')),
    FOREIGN KEY (preferred_genre_id) REFERENCES genres(genre_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE watch_history (
    watch_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    content_id INT,
    watch_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    watch_duration_minutes INT,
    is_completed BOOLEAN DEFAULT FALSE,
    device_type VARCHAR(20),
    CHECK (device_type IN ('mobile', 'tablet', 'desktop', 'smart_tv')),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (content_id) REFERENCES content(content_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE reviews (
    review_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    content_id INT,
    rating INT,
    review_text TEXT,
    review_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    helpful_count INT DEFAULT 0,
    CHECK (rating >= 1 AND rating <= 10),
    UNIQUE(user_id, content_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (content_id) REFERENCES content(content_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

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