#!/bin/bash
# OpenClaw Memory Stack - Initialize All Databases Script
# Runs all DB initialization in the correct order
#
# Usage: ./init-all-databases.sh
#
# Steps:
#   1. python3 test_all_connections.py → must all PASS before continuing
#   2. psql $NEON_DATABASE_URL -f neon_schema.sql
#   3. python3 mongodb_schema.py
#   4. snowsql or Python fallback for Snowflake setup
#   5. python3 test_all_connections.py → verify again
#   6. Print: "All databases initialized ✓"
#
# Takes no arguments — reads all credentials from environment variables.
# Exits 1 if any step fails, prints which step failed.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PART5_DIR="$(dirname "$SCRIPT_DIR")"
DB_DIR="$PART5_DIR/db"

echo "=============================================="
echo "OpenClaw Memory Stack - Database Initialization"
echo "=============================================="
echo ""

# Check required environment variables
echo "Checking environment variables..."
REQUIRED_VARS=(
    "REDIS_REST_URL"
    "REDIS_REST_TOKEN"
    "NEON_DATABASE_URL"
    "MONGODB_URI"
    "SF_ACCOUNT"
    "SF_PAT"
    "AZURE_STORAGE_CONNECTION_STRING"
)

MISSING_VARS=()
for var in "${REQUIRED_VARS[@]}"; do
    if [[ -z "${!var}" ]]; then
        MISSING_VARS+=("$var")
    fi
done

if [[ ${#MISSING_VARS[@]} -gt 0 ]]; then
    echo "ERROR: Missing required environment variables:"
    for var in "${MISSING_VARS[@]}"; do
        echo "  - $var"
    done
    echo ""
    echo "Please set all required variables before running this script."
    exit 1
fi

echo "All required environment variables present."
echo ""

# Step 1: Initial connection test
echo "=============================================="
echo "Step 1: Testing initial database connections"
echo "=============================================="
echo ""

if python3 "$DB_DIR/test_all_connections.py"; then
    echo ""
    echo "✓ All database connections verified"
else
    echo ""
    echo "✗ Step 1 FAILED: Database connection test failed"
    echo "Please check your connection strings and credentials."
    exit 1
fi

echo ""

# Step 2: Initialize Neon Postgres schema
echo "=============================================="
echo "Step 2: Initializing Neon Postgres schema"
echo "=============================================="
echo ""

if command -v psql &> /dev/null; then
    if psql "$NEON_DATABASE_URL" -f "$DB_DIR/neon_schema.sql"; then
        echo "✓ Neon Postgres schema created successfully"
    else
        echo "✗ Step 2 FAILED: Failed to create Neon Postgres schema"
        exit 1
    fi
else
    echo "WARNING: psql not found, using Python fallback..."
    python3 -c "
import psycopg2
import os

conn = psycopg2.connect(os.environ['NEON_DATABASE_URL'])
cur = conn.cursor()

with open('$DB_DIR/neon_schema.sql', 'r') as f:
    schema = f.read()

# Execute schema (split by statements)
for statement in schema.split(';'):
    statement = statement.strip()
    if statement and not statement.startswith('--'):
        try:
            cur.execute(statement)
        except psycopg2.errors.DuplicateObject:
            pass  # Object already exists

conn.commit()
cur.close()
conn.close()
print('✓ Neon Postgres schema created successfully (Python fallback)')
"
fi

echo ""

# Step 3: Initialize MongoDB schema
echo "=============================================="
echo "Step 3: Initializing MongoDB Atlas collections"
echo "=============================================="
echo ""

if python3 "$DB_DIR/mongodb_schema.py"; then
    echo "✓ MongoDB collections and indexes created successfully"
else
    echo "✗ Step 3 FAILED: Failed to create MongoDB schema"
    exit 1
fi

echo ""

# Step 4: Initialize Snowflake Cortex Search
echo "=============================================="
echo "Step 4: Initializing Snowflake Cortex Search"
echo "=============================================="
echo ""

SNOWFLAKE_SUCCESS=false

# Try snowsql CLI first
if command -v snowsql &> /dev/null; then
    echo "Using snowsql CLI..."
    if snowsql -a "$SF_ACCOUNT" --authenticator oauth --token "$SF_PAT" \
         -f "$DB_DIR/snowflake_setup.sql" 2>/dev/null; then
        SNOWFLAKE_SUCCESS=true
        echo "✓ Snowflake Cortex Search setup completed (snowsql)"
    fi
fi

# Fallback to Python
if [[ "$SNOWFLAKE_SUCCESS" == "false" ]]; then
    echo "Using Python snowflake.connector..."
    
    python3 << 'PYTHON_SCRIPT'
import os
import snowflake.connector

account = os.environ.get('SF_ACCOUNT')
token = os.environ.get('SF_PAT')

try:
    conn = snowflake.connector.connect(
        account=account,
        authenticator='oauth',
        token=token
    )
    cur = conn.cursor()
    
    # Read and execute setup script
    with open('PART5_DIR/db/snowflake_setup.sql'.replace('PART5_DIR', os.environ.get('SCRIPT_DIR', '.')), 'r') as f:
        setup_sql = f.read()
    
    # Split and execute statements
    for statement in setup_sql.split(';'):
        statement = statement.strip()
        if statement and not statement.startswith('--'):
            try:
                cur.execute(statement)
            except snowflake.connector.errors.ProgrammingError as e:
                if 'already exists' in str(e).lower():
                    pass  # Object already exists
                else:
                    raise
    
    conn.commit()
    cur.close()
    conn.close()
    print('✓ Snowflake Cortex Search setup completed (Python)')
    
except Exception as e:
    print(f'✗ Snowflake setup failed: {e}')
    exit(1)
PYTHON_SCRIPT
    
    if [[ $? -eq 0 ]]; then
        SNOWFLAKE_SUCCESS=true
    fi
fi

if [[ "$SNOWFLAKE_SUCCESS" == "false" ]]; then
    echo "✗ Step 4 FAILED: Failed to initialize Snowflake Cortex Search"
    exit 1
fi

echo ""

# Step 5: Verify all connections again
echo "=============================================="
echo "Step 5: Verifying all database connections"
echo "=============================================="
echo ""

if python3 "$DB_DIR/test_all_connections.py"; then
    echo ""
    echo "✓ All database connections verified after initialization"
else
    echo ""
    echo "✗ Step 5 FAILED: Database connection verification failed"
    echo "Some initialization may have failed."
    exit 1
fi

echo ""

# Step 6: Final summary
echo "=============================================="
echo "Database Initialization Complete"
echo "=============================================="
echo ""
echo "All databases initialized ✓"
echo ""
echo "Initialized:"
echo "  ✓ Neon Postgres (memory_facts, session_history, user_preferences, deploy_history, space_registry)"
echo "  ✓ MongoDB Atlas (artifacts, deploy_history, task_results)"
echo "  ✓ Snowflake Cortex Search (openclaw_memory service)"
echo "  ✓ Upstash Redis (ready for cache operations)"
echo "  ✓ Azure Table Storage (ready for session logs)"
echo "  ✓ Azure Blob Storage (ready for backups)"
echo ""
echo "Next steps:"
echo "  1. Run KEEPER dry-run: python3 $PART5_DIR/scripts/keeper_cron.py --dry-run"
echo "  2. Install systemd timer: sudo $PART5_DIR/scripts/install-memory.sh"
echo ""
