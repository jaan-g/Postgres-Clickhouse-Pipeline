-- Create a database for the project
CREATE DATABASE IF NOT EXISTS ads;

-- Advertiser dimension
-- Using ReplacingMergeTree to handle updates to advertiser names.
-- It keeps the row with the latest 'updated_at' timestamp.
CREATE TABLE IF NOT EXISTS ads.advertiser_dim  (
    id UInt32,
    name           String,
    created_at     DateTime,
    updated_at     DateTime
) ENGINE = ReplacingMergeTree(updated_at)
PARTITION BY toYYYYMM(created_at)
ORDER BY id;

-- Campaign dimension
-- Using ReplacingMergeTree to handle updates to campaign details like bid or budget.
CREATE TABLE IF NOT EXISTS ads.campaign_dim (
    id   UInt32,
    advertiser_id UInt32,
    name          String,
    bid           Float32,
    budget        Float32,
    start_date    Date,
    end_date      Date,
    created_at    DateTime,
    updated_at    DateTime
) ENGINE = ReplacingMergeTree(updated_at)
PARTITION BY toYYYYMM(start_date)
ORDER BY id;

-- Using MergeTree for high-volume, append-only event data.
-- The ORDER BY clause is crucial for query performance.
-- 3. Raw impressions fact
CREATE TABLE IF NOT EXISTS ads.raw_impressions (
    id          UInt32,
    campaign_id UInt32,
    created_at  DateTime
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(created_at)
ORDER BY (campaign_id, created_at);

-- 4. Raw clicks fact
CREATE TABLE IF NOT EXISTS ads.raw_clicks (
    id          UInt32,
    campaign_id UInt32,
    created_at  DateTime
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(created_at)
ORDER BY (campaign_id, created_at);

-- 5. Consolidated event table (optional: for easier KPI queries)
CREATE TABLE IF NOT EXISTS ads.fact_events (
    event_date   Date,
    event_time   DateTime,
    campaign_id  UInt32,
    advertiser_id UInt32,
    event_type   Enum8('impression' = 1, 'click' = 2)
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(event_date)
ORDER BY (campaign_id, event_date);