-- Snowflake Cortex Search Setup for OpenClaw Memory Stack
-- Region: Azure East US 2 (MUST match Neon and Azure VM region)
-- Auth: PAT token only (authenticator='oauth', token=SF_PAT)
-- NEVER use username/password

-- Step 1: Create database and schema (run as ACCOUNTADMIN)
CREATE DATABASE IF NOT EXISTS openclaw;
CREATE SCHEMA IF NOT EXISTS openclaw.memory;

-- Use the schema
USE SCHEMA openclaw.memory;

-- Step 2: Create warehouse for Cortex Search (XSMALL is sufficient)
CREATE WAREHOUSE IF NOT EXISTS openclaw_wh
    WAREHOUSE_SIZE = XSMALL
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE;

-- Step 3: Create memory_facts table (mirrors Neon structure for Cortex Search)
CREATE TABLE IF NOT EXISTS memory_facts (
    id              VARCHAR(36) PRIMARY KEY,  -- UUID as string
    content         TEXT NOT NULL,
    category        VARCHAR(50) NOT NULL,
    agent_id        VARCHAR(20) NOT NULL,
    created_at      TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    importance_score FLOAT DEFAULT 0.5
);

-- Step 4: Create Cortex Search Service
-- This enables semantic/vector search over memory facts
-- TARGET_LAG='1 hour' means index rebuilds within 1 hour of data changes
CREATE OR REPLACE CORTEX SEARCH SERVICE openclaw_memory
    ON content
    ATTRIBUTES category, agent_id, created_at
    WAREHOUSE = openclaw_wh
    TARGET_LAG = '1 hour'
    AS SELECT
        content AS content_column,
        category,
        agent_id,
        created_at
    FROM openclaw.memory.memory_facts
    WHERE content IS NOT NULL;

-- Step 5: Grant permissions (adjust role name as needed)
-- GRANT USAGE ON WAREHOUSE openclaw_wh TO ROLE YOUR_ROLE;
-- GRANT SELECT ON TABLE openclaw.memory.memory_facts TO ROLE YOUR_ROLE;
-- GRANT USAGE ON CORTEX SEARCH SERVICE openclaw_memory TO ROLE YOUR_ROLE;

-- Query examples:
-- 1. Search for facts about "Python":
--    CALL CORTEX_SEARCH_SERVICE('openclaw_memory', 'Python', 5);
--
-- 2. Search with attribute filter:
--    CALL CORTEX_SEARCH_SERVICE('openclaw_memory', 'database', 
--         FILTER => '{"category": "fact"}', TOP_N => 10);

-- REST API endpoint for Cortex Search:
-- POST https://{SF_ACCOUNT}.snowflakecomputing.com/api/v2/cortex/search
-- Body: {"service_name": "openclaw_memory", "query": "...", "limit": 5}
