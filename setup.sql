-- =======================================================
-- AI MEDIA FACTORY V5 - SUPABASE SCHEMA SETUP
-- =======================================================

-- 1. Create Enums
CREATE TYPE video_status AS ENUM ('UNREAD', 'PROCESSING', 'VALIDATING', 'RENDERING', 'COMPLETED');
CREATE TYPE category_type AS ENUM ('NEWS', 'FINANCE', 'TECH');

-- 2. Create `news_clusters` Table
-- Purpose: Groups multiple scraped articles of the same event
CREATE TABLE news_clusters (
    id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    category category_type DEFAULT 'NEWS',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    resolved BOOLEAN DEFAULT FALSE -- Flag if this cluster has been processed by AI
);

-- 3. Create `video_pipeline` Table
-- Purpose: Tracks the lifecycle of a video from source URLs to final render
CREATE TABLE video_pipeline (
    id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    cluster_id UUID REFERENCES news_clusters(id) ON DELETE SET NULL, -- Link to AI cluster
    url_hash VARCHAR(255) UNIQUE, -- To prevent duplicate single-source entries
    title VARCHAR(500) NOT NULL,
    content TEXT,
    category category_type DEFAULT 'NEWS',
    status video_status DEFAULT 'UNREAD',
    scheduled_time TIMESTAMP WITH TIME ZONE,
    priority_score INTEGER DEFAULT 5 CHECK (priority_score >= 1 AND priority_score <= 10),
    metadata JSONB DEFAULT '{}'::JSONB, -- Will store script, visual_prompts, subtitles, etc.
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 4. Create `asset_registry` Table
-- Purpose: Prevents regenerating the same visuals/audio
CREATE TABLE asset_registry (
    id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    file_type VARCHAR(50) NOT NULL, -- e.g., 'image/png', 'audio/mp3'
    checksum VARCHAR(255) UNIQUE NOT NULL, -- MD5 or SHA256 of the prompt/text to prevent reuse
    storage_path VARCHAR(1000) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Note: Enable RLS (Row Level Security) and create policies if accessing from frontend.
-- Since this is a backend script using Service Role Key, RLS policies are optional.
