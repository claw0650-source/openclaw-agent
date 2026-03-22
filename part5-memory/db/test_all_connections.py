"""
Test all 6 database connections for OpenClaw Memory Stack

Usage:
    python test_all_connections.py

Environment variables required:
    - REDIS_REST_URL
    - REDIS_REST_TOKEN
    - NEON_DATABASE_URL
    - MONGODB_URI
    - SF_ACCOUNT
    - SF_PAT
    - AZURE_STORAGE_CONNECTION_STRING

Prints PASS/FAIL for each database connection.
"""

import os
import sys
from datetime import datetime


def test_redis():
    """Test Upstash Redis REST connection."""
    try:
        from upstash_redis import Redis
        
        url = os.environ.get("REDIS_REST_URL")
        token = os.environ.get("REDIS_REST_TOKEN")
        
        if not url or not token:
            return False, "Missing REDIS_REST_URL or REDIS_REST_TOKEN"
        
        client = Redis(url=url, token=token)
        client.set("test_key", "test_value")
        result = client.get("test_key")
        client.delete("test_key")
        
        if result == "test_value":
            return True, "Connected and read/write successful"
        return False, "Read/write mismatch"
        
    except ImportError:
        return False, "upstash-redis not installed (pip install upstash-redis)"
    except Exception as e:
        return False, str(e)


def test_neon():
    """Test Neon Postgres connection."""
    try:
        import psycopg2
        
        url = os.environ.get("NEON_DATABASE_URL")
        if not url:
            return False, "Missing NEON_DATABASE_URL"
        
        conn = psycopg2.connect(url)
        cur = conn.cursor()
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        cur.close()
        conn.close()
        
        return True, f"Connected: {version[:50]}..."
        
    except ImportError:
        return False, "psycopg2 not installed (pip install psycopg2-binary)"
    except Exception as e:
        return False, str(e)


def test_snowflake():
    """Test Snowflake connection with PAT auth."""
    try:
        import snowflake.connector
        
        account = os.environ.get("SF_ACCOUNT")
        token = os.environ.get("SF_PAT")
        
        if not account or not token:
            return False, "Missing SF_ACCOUNT or SF_PAT"
        
        # PAT auth: authenticator='oauth', token=SF_PAT
        conn = snowflake.connector.connect(
            account=account,
            authenticator='oauth',
            token=token,
            warehouse='openclaw_wh',
            database='openclaw',
            schema='memory'
        )
        
        cur = conn.cursor()
        cur.execute("SELECT CURRENT_VERSION();")
        version = cur.fetchone()[0]
        cur.close()
        conn.close()
        
        return True, f"Connected: Snowflake version {version}"
        
    except ImportError:
        return False, "snowflake-connector-python not installed"
    except Exception as e:
        return False, str(e)


def test_mongodb():
    """Test MongoDB Atlas connection."""
    try:
        from pymongo import MongoClient
        
        uri = os.environ.get("MONGODB_URI")
        if not uri:
            return False, "Missing MONGODB_URI"
        
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        # Ping the server
        client.admin.command('ping')
        client.close()
        
        return True, "Connected and ping successful"
        
    except ImportError:
        return False, "pymongo not installed (pip install pymongo)"
    except Exception as e:
        return False, str(e)


def test_azure_table():
    """Test Azure Table Storage connection."""
    try:
        from azure.data.tables import TableServiceClient
        
        conn_string = os.environ.get("AZURE_STORAGE_CONNECTION_STRING")
        if not conn_string:
            return False, "Missing AZURE_STORAGE_CONNECTION_STRING"
        
        service_client = TableServiceClient.from_connection_string(conn_string)
        
        # List tables to verify connection
        tables = list(service_client.list_tables())
        
        return True, f"Connected: {len(tables)} tables found"
        
    except ImportError:
        return False, "azure-data-tables not installed (pip install azure-data-tables)"
    except Exception as e:
        return False, str(e)


def test_azure_blob():
    """Test Azure Blob Storage connection."""
    try:
        from azure.storage.blob import BlobServiceClient
        
        conn_string = os.environ.get("AZURE_STORAGE_CONNECTION_STRING")
        if not conn_string:
            return False, "Missing AZURE_STORAGE_CONNECTION_STRING"
        
        service_client = BlobServiceClient.from_connection_string(conn_string)
        
        # List containers to verify connection
        containers = list(service_client.list_containers())
        
        return True, f"Connected: {len(containers)} containers found"
        
    except ImportError:
        return False, "azure-storage-blob not installed (pip install azure-storage-blob)"
    except Exception as e:
        return False, str(e)


def main():
    """Run all connection tests and print results."""
    print("=" * 60)
    print("OpenClaw Memory Stack - Database Connection Tests")
    print(f"Time: {datetime.now().isoformat()}")
    print("=" * 60)
    
    tests = [
        ("Upstash Redis", test_redis),
        ("Neon Postgres", test_neon),
        ("Snowflake Cortex", test_snowflake),
        ("MongoDB Atlas", test_mongodb),
        ("Azure Table Storage", test_azure_table),
        ("Azure Blob Storage", test_azure_blob),
    ]
    
    results = []
    for name, test_func in tests:
        print(f"\nTesting {name}...", end=" ")
        success, message = test_func()
        status = "PASS" if success else "FAIL"
        print(f"{status}")
        print(f"  → {message}")
        results.append((name, success, message))
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    
    for name, success, message in results:
        icon = "✓" if success else "✗"
        print(f"  {icon} {name}: {status}")
    
    print(f"\nTotal: {passed}/{total} databases connected")
    
    if passed == total:
        print("\n✓ All database connections successful!")
        return 0
    else:
        print(f"\n✗ {total - passed} database(s) failed to connect")
        return 1


if __name__ == "__main__":
    sys.exit(main())
