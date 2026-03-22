-- Neon Postgres Schema for OpenClaw Memory Stack
-- Region: Azure East US 2 (critical for low latency from Azure VM)
-- Run this once after creating your Neon project

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- memory_facts: Long-term memory facts compressed by KEEPER at 2am
-- Used by: KEEPER (write), NEXUS/agents (read via Cortex Search)
CREATE TABLE IF NOT EXISTS memory_facts (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    content         TEXT NOT NULL,
    category        VARCHAR(50) NOT NULL DEFAULT 'fact',  -- fact | preference | code_pattern
    agent_id        VARCHAR(20) NOT NULL,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    importance_score FLOAT DEFAULT 0.5
);

CREATE INDEX IF NOT EXISTS idx_memory_facts_category ON memory_facts(category);
CREATE INDEX IF NOT EXISTS idx_memory_facts_agent_id ON memory_facts(agent_id);
CREATE INDEX IF NOT EXISTS idx_memory_facts_created_at ON memory_facts(created_at);

-- session_history: Conversation history for all agents
-- Used by: All agents (write), KEEPER (read for compression)
CREATE TABLE IF NOT EXISTS session_history (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_id        VARCHAR(20) NOT NULL,
    session_id      VARCHAR(100) NOT NULL,
    role            VARCHAR(10) NOT NULL,  -- user | assistant | system
    content         TEXT NOT NULL,
    tokens          INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_session_history_agent_id ON session_history(agent_id);
CREATE INDEX IF NOT EXISTS idx_session_history_session_id ON session_history(session_id);
CREATE INDEX IF NOT EXISTS idx_session_history_created_at ON session_history(created_at);

-- user_preferences: User configuration and preferences
-- Used by: NEXUS/CODER (read), KEEPER (write)
CREATE TABLE IF NOT EXISTS user_preferences (
    key             VARCHAR(100) PRIMARY KEY,
    value           TEXT NOT NULL,
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- deploy_history: Record of all HF Space deployments
-- Used by: BUILDER (write), NEXUS (read)
CREATE TABLE IF NOT EXISTS deploy_history (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    space_name      VARCHAR(100) NOT NULL,
    space_url       TEXT NOT NULL,
    pr_number       INTEGER,
    status          VARCHAR(20) NOT NULL,  -- building | running | failed | merged
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    validated_at    TIMESTAMP WITH TIME ZONE
);

CREATE INDEX IF NOT EXISTS idx_deploy_history_space_name ON deploy_history(space_name);
CREATE INDEX IF NOT EXISTS idx_deploy_history_status ON deploy_history(status);

-- space_registry: Current registry of all worker Spaces with health status
-- Used by: BUILDER (write), All agents (read for tool lookup)
CREATE TABLE IF NOT EXISTS space_registry (
    space_name          VARCHAR(100) PRIMARY KEY,
    space_url           TEXT NOT NULL,
    worker_secret_ref   VARCHAR(50),  -- Reference to HF Space Secret name
    health_last_ok      TIMESTAMP WITH TIME ZONE,
    endpoints_json      JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_space_registry_health ON space_registry(health_last_ok);
