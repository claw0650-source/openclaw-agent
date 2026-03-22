# Written by Part 5 (Qwen Coder) — do not edit here
# Unified memory client for OpenClaw Memory Stack
# Supports: Snowflake Cortex Search, Neon Postgres, Upstash Redis,
#           MongoDB Atlas, Azure Table Storage, Azure Blob Storage

import os
import json
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)


class MemClient:
    """
    Unified client for OpenClaw's 6-layer memory stack.
    
    All credentials from environment variables:
        - REDIS_REST_URL, REDIS_REST_TOKEN (Upstash Redis)
        - NEON_DATABASE_URL (Neon Postgres)
        - SF_ACCOUNT, SF_PAT (Snowflake Cortex Search)
        - MONGODB_URI (MongoDB Atlas)
        - AZURE_STORAGE_CONNECTION_STRING (Azure Table + Blob)
    """
    
    def __init__(self):
        self._redis = None
        self._neon_conn = None
        self._snowflake_conn = None
        self._mongo_client = None
        self._table_service = None
        self._blob_service = None
        
        # Lazy load connections on first use
        self._init_redis()
        self._init_neon()
        self._init_snowflake()
        self._init_mongo()
        self._init_azure()
    
    # ==================== Internal Init Methods ====================
    
    def _init_redis(self):
        """Initialize Upstash Redis REST client."""
        try:
            from upstash_redis import Redis
            url = os.environ.get("REDIS_REST_URL")
            token = os.environ.get("REDIS_REST_TOKEN")
            if url and token:
                self._redis = Redis(url=url, token=token)
                logger.debug("Redis initialized")
        except ImportError:
            logger.warning("upstash-redis not installed")
        except Exception as e:
            logger.warning(f"Redis init failed: {e}")
    
    def _init_neon(self):
        """Initialize Neon Postgres connection."""
        try:
            import psycopg2
            from psycopg2 import pool
            url = os.environ.get("NEON_DATABASE_URL")
            if url:
                self._neon_pool = pool.SimpleConnectionPool(1, 5, url)
                logger.debug("Neon connection pool initialized")
        except ImportError:
            logger.warning("psycopg2 not installed")
        except Exception as e:
            logger.warning(f"Neon init failed: {e}")
    
    def _init_snowflake(self):
        """Initialize Snowflake connection with PAT auth."""
        try:
            import snowflake.connector
            account = os.environ.get("SF_ACCOUNT")
            token = os.environ.get("SF_PAT")
            if account and token:
                self._snowflake_conn = snowflake.connector.connect(
                    account=account,
                    authenticator='oauth',
                    token=token,
                    warehouse='openclaw_wh',
                    database='openclaw',
                    schema='memory'
                )
                logger.debug("Snowflake initialized")
        except ImportError:
            logger.warning("snowflake-connector-python not installed")
        except Exception as e:
            logger.warning(f"Snowflake init failed: {e}")
    
    def _init_mongo(self):
        """Initialize MongoDB Atlas client."""
        try:
            from pymongo import MongoClient
            uri = os.environ.get("MONGODB_URI")
            if uri:
                self._mongo_client = MongoClient(uri, serverSelectionTimeoutMS=5000)
                # Trigger connection
                self._mongo_client.admin.command('ping')
                logger.debug("MongoDB initialized")
        except ImportError:
            logger.warning("pymongo not installed")
        except Exception as e:
            logger.warning(f"MongoDB init failed: {e}")
    
    def _init_azure(self):
        """Initialize Azure Table and Blob clients."""
        try:
            from azure.data.tables import TableServiceClient
            from azure.storage.blob import BlobServiceClient
            conn_string = os.environ.get("AZURE_STORAGE_CONNECTION_STRING")
            if conn_string:
                self._table_service = TableServiceClient.from_connection_string(conn_string)
                self._blob_service = BlobServiceClient.from_connection_string(conn_string)
                logger.debug("Azure Table and Blob initialized")
        except ImportError:
            logger.warning("azure packages not installed")
        except Exception as e:
            logger.warning(f"Azure init failed: {e}")
    
    def _get_neon_conn(self):
        """Get connection from Neon pool."""
        if self._neon_pool:
            return self._neon_pool.getconn()
        return None
    
    def _release_neon_conn(self, conn):
        """Return connection to Neon pool."""
        if self._neon_pool and conn:
            self._neon_pool.putconn(conn)
    
    # ==================== Snowflake Cortex Search ====================
    
    def search_memory(self, query: str, limit: int = 5) -> List[Dict]:
        """
        Search memory using Snowflake Cortex Search.
        
        Args:
            query: Search query string
            limit: Maximum number of results (default 5)
            
        Returns:
            List of dicts with keys: content, category, agent_id, created_at, importance_score
        """
        if not self._snowflake_conn:
            logger.error("Snowflake not initialized")
            return []
        
        try:
            cur = self._snowflake_conn.cursor()
            # Call Cortex Search Service
            cur.execute("""
                CALL CORTEX_SEARCH_SERVICE('openclaw_memory', %s, TOP_N => %s)
            """, (query, limit))
            
            results = []
            for row in cur.fetchall():
                results.append({
                    "content": row[0],
                    "category": row[1],
                    "agent_id": row[2],
                    "created_at": str(row[3]) if row[3] else None,
                    "importance_score": row[4] if len(row) > 4 else 0.5
                })
            
            cur.close()
            logger.debug(f"Snowflake search returned {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"Snowflake search failed: {e}")
            return []
    
    # ==================== Neon Postgres ====================
    
    def write_fact(self, content: str, category: str, agent_id: str, 
                   importance_score: float = 0.5) -> Optional[str]:
        """
        Write a fact to Neon Postgres memory_facts table.
        
        Args:
            content: The fact content
            category: One of 'fact', 'preference', 'code_pattern'
            agent_id: Agent ID that created this fact
            importance_score: Float 0.0-1.0 (default 0.5)
            
        Returns:
            UUID of the created fact, or None on failure
        """
        conn = self._get_neon_conn()
        if not conn:
            logger.error("Neon not initialized")
            return None
        
        try:
            cur = conn.cursor()
            fact_id = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO memory_facts (id, content, category, agent_id, importance_score)
                VALUES (%s, %s, %s, %s, %s)
            """, (fact_id, content, category, agent_id, importance_score))
            conn.commit()
            cur.close()
            logger.debug(f"Fact written: {fact_id}")
            return fact_id
            
        except Exception as e:
            logger.error(f"Neon write_fact failed: {e}")
            conn.rollback()
            return None
        finally:
            self._release_neon_conn(conn)
    
    def get_session(self, session_id: str) -> List[Dict]:
        """
        Get session history from Neon Postgres.
        
        Args:
            session_id: Session ID to retrieve
            
        Returns:
            List of session messages with keys: id, agent_id, role, content, tokens, created_at
        """
        conn = self._get_neon_conn()
        if not conn:
            logger.error("Neon not initialized")
            return []
        
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, agent_id, session_id, role, content, tokens, created_at
                FROM session_history
                WHERE session_id = %s
                ORDER BY created_at ASC
            """, (session_id,))
            
            results = []
            for row in cur.fetchall():
                results.append({
                    "id": str(row[0]),
                    "agent_id": row[1],
                    "session_id": row[2],
                    "role": row[3],
                    "content": row[4],
                    "tokens": row[5],
                    "created_at": str(row[6]) if row[6] else None
                })
            
            cur.close()
            return results
            
        except Exception as e:
            logger.error(f"Neon get_session failed: {e}")
            return []
        finally:
            self._release_neon_conn(conn)
    
    def register_space(self, name: str, url: str, secret_ref: str, 
                       endpoints: Dict[str, Any]) -> bool:
        """
        Register a Space in Neon space_registry table.
        
        Args:
            name: Space name (e.g., 'llm-worker')
            url: Full Space URL
            secret_ref: HF Space Secret reference name
            endpoints: Dict of endpoint definitions
            
        Returns:
            True on success, False on failure
        """
        conn = self._get_neon_conn()
        if not conn:
            logger.error("Neon not initialized")
            return False
        
        try:
            cur = conn.cursor()
            endpoints_json = json.dumps(endpoints)
            cur.execute("""
                INSERT INTO space_registry (space_name, space_url, worker_secret_ref, endpoints_json)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (space_name) DO UPDATE SET
                    space_url = EXCLUDED.space_url,
                    worker_secret_ref = EXCLUDED.worker_secret_ref,
                    endpoints_json = EXCLUDED.endpoints_json,
                    health_last_ok = CURRENT_TIMESTAMP
            """, (name, url, secret_ref, endpoints_json))
            conn.commit()
            cur.close()
            logger.debug(f"Space registered: {name}")
            return True
            
        except Exception as e:
            logger.error(f"Neon register_space failed: {e}")
            conn.rollback()
            return False
        finally:
            self._release_neon_conn(conn)
    
    def get_space_registry(self) -> List[Dict]:
        """
        Get all registered Spaces from Neon space_registry table.
        
        Returns:
            List of Space registrations
        """
        conn = self._get_neon_conn()
        if not conn:
            logger.error("Neon not initialized")
            return []
        
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT space_name, space_url, worker_secret_ref, health_last_ok, endpoints_json
                FROM space_registry
                ORDER BY space_name
            """)
            
            results = []
            for row in cur.fetchall():
                results.append({
                    "space_name": row[0],
                    "space_url": row[1],
                    "worker_secret_ref": row[2],
                    "health_last_ok": str(row[3]) if row[3] else None,
                    "endpoints": json.loads(row[4]) if row[4] else {}
                })
            
            cur.close()
            return results
            
        except Exception as e:
            logger.error(f"Neon get_space_registry failed: {e}")
            return []
        finally:
            self._release_neon_conn(conn)
    
    # ==================== Upstash Redis (Cache) ====================
    
    def cache_set(self, key: str, value: str, ttl_seconds: int = 3600) -> bool:
        """
        Set a value in Upstash Redis cache.
        
        Args:
            key: Cache key
            value: Value to store
            ttl_seconds: Time-to-live in seconds (default 3600)
            
        Returns:
            True on success, False on failure
        """
        if not self._redis:
            logger.error("Redis not initialized")
            return False
        
        try:
            self._redis.setex(key, ttl_seconds, value)
            logger.debug(f"Cache set: {key} (TTL: {ttl_seconds}s)")
            return True
        except Exception as e:
            logger.error(f"Redis cache_set failed: {e}")
            return False
    
    def cache_get(self, key: str) -> Optional[str]:
        """
        Get a value from Upstash Redis cache.
        
        Args:
            key: Cache key
            
        Returns:
            Value if found, None otherwise
        """
        if not self._redis:
            logger.error("Redis not initialized")
            return None
        
        try:
            result = self._redis.get(key)
            return result
        except Exception as e:
            logger.error(f"Redis cache_get failed: {e}")
            return None
    
    # ==================== MongoDB Atlas (Artifacts) ====================
    
    def save_artifact(self, name: str, url: str, metadata: Dict[str, Any]) -> bool:
        """
        Save an artifact to MongoDB Atlas.
        
        Args:
            name: Artifact name (unique identifier)
            url: URL where artifact is hosted
            metadata: Additional metadata dict
            
        Returns:
            True on success, False on failure
        """
        if not self._mongo_client:
            logger.error("MongoDB not initialized")
            return False
        
        try:
            db = self._mongo_client["openclaw"]
            collection = db["artifacts"]
            
            doc = {
                "name": name,
                "url": url,
                "metadata": metadata,
                "created_at": datetime.now(timezone.utc)
            }
            
            # Upsert by name
            collection.update_one(
                {"name": name},
                {"$set": doc},
                upsert=True
            )
            
            logger.debug(f"Artifact saved: {name}")
            return True
            
        except Exception as e:
            logger.error(f"MongoDB save_artifact failed: {e}")
            return False
    
    def get_artifact(self, name: str) -> Optional[Dict]:
        """
        Get an artifact from MongoDB Atlas.
        
        Args:
            name: Artifact name
            
        Returns:
            Artifact dict if found, None otherwise
        """
        if not self._mongo_client:
            logger.error("MongoDB not initialized")
            return None
        
        try:
            db = self._mongo_client["openclaw"]
            collection = db["artifacts"]
            
            doc = collection.find_one({"name": name})
            
            if doc:
                # Remove MongoDB _id
                doc.pop("_id", None)
                return doc
            return None
            
        except Exception as e:
            logger.error(f"MongoDB get_artifact failed: {e}")
            return None
    
    # ==================== Azure Table Storage (Session Logs) ====================
    
    def append_session(self, agent_id: str, session_id: str, role: str, 
                       content: str, tokens: int) -> bool:
        """
        Append a session log entry to Azure Table Storage.
        
        Args:
            agent_id: Agent ID
            session_id: Session ID
            role: Message role (user/assistant/system)
            content: Message content
            tokens: Token count
            
        Returns:
            True on success, False on failure
        """
        if not self._table_service:
            logger.error("Azure Table not initialized")
            return False
        
        try:
            from azure.data.tables import TableServiceClient
            
            # Use session_logs table
            table_name = "sessionlogs"
            
            # Create table if not exists
            try:
                self._table_service.create_table(table_name)
            except Exception:
                pass  # Table may already exist
            
            # Get table client
            table_client = self._table_service.get_table_client(table_name)
            
            # Create entity with PartitionKey=agent_id, RowKey=unique
            entity = {
                "PartitionKey": agent_id,
                "RowKey": f"{session_id}_{datetime.now(timezone.utc).isoformat()}",
                "session_id": session_id,
                "role": role,
                "content": content,
                "tokens": tokens,
                "timestamp": datetime.now(timezone.utc)
            }
            
            table_client.upsert_entity(entity)
            logger.debug(f"Session appended: {agent_id}/{session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Azure Table append_session failed: {e}")
            return False
    
    # ==================== Azure Blob Storage (Backups) ====================
    
    def backup_workspace(self, workspace_path: str, backup_name: str) -> Optional[str]:
        """
        Backup a workspace to Azure Blob Storage.
        
        Args:
            workspace_path: Local path to workspace directory
            backup_name: Name for the backup blob
            
        Returns:
            Blob URL on success, None on failure
        """
        if not self._blob_service:
            logger.error("Azure Blob not initialized")
            return None
        
        try:
            import tarfile
            import io
            
            # Create tar.gz in memory
            tar_buffer = io.BytesIO()
            with tarfile.open(fileobj=tar_buffer, mode='w:gz') as tar:
                tar.add(workspace_path, arcname=os.path.basename(workspace_path))
            
            tar_buffer.seek(0)
            
            # Upload to blob
            container_name = "backups"
            
            # Create container if not exists
            try:
                self._blob_service.create_container(container_name)
            except Exception:
                pass  # Container may already exist
            
            blob_client = self._blob_service.get_blob_client(container_name, backup_name)
            blob_client.upload_blob(tar_buffer.getvalue(), overwrite=True)
            
            blob_url = blob_client.url
            logger.debug(f"Backup uploaded: {blob_url}")
            return blob_url
            
        except Exception as e:
            logger.error(f"Azure Blob backup_workspace failed: {e}")
            return None
    
    # ==================== Utility Methods ====================
    
    def health_check(self) -> Dict[str, bool]:
        """
        Check health of all database connections.
        
        Returns:
            Dict with database names as keys and health status as values
        """
        results = {}
        
        # Redis
        try:
            if self._redis:
                self._redis.ping()
                results["redis"] = True
            else:
                results["redis"] = False
        except Exception:
            results["redis"] = False
        
        # Neon
        try:
            conn = self._get_neon_conn()
            if conn:
                cur = conn.cursor()
                cur.execute("SELECT 1")
                cur.close()
                self._release_neon_conn(conn)
                results["neon"] = True
            else:
                results["neon"] = False
        except Exception:
            results["neon"] = False
        
        # Snowflake
        try:
            if self._snowflake_conn:
                cur = self._snowflake_conn.cursor()
                cur.execute("SELECT 1")
                cur.close()
                results["snowflake"] = True
            else:
                results["snowflake"] = False
        except Exception:
            results["snowflake"] = False
        
        # MongoDB
        try:
            if self._mongo_client:
                self._mongo_client.admin.command('ping')
                results["mongodb"] = True
            else:
                results["mongodb"] = False
        except Exception:
            results["mongodb"] = False
        
        # Azure Table
        try:
            if self._table_service:
                list(self._table_service.list_tables())
                results["azure_table"] = True
            else:
                results["azure_table"] = False
        except Exception:
            results["azure_table"] = False
        
        # Azure Blob
        try:
            if self._blob_service:
                list(self._blob_service.list_containers())
                results["azure_blob"] = True
            else:
                results["azure_blob"] = False
        except Exception:
            results["azure_blob"] = False
        
        return results
    
    def close(self):
        """Close all database connections."""
        if self._neon_pool:
            self._neon_pool.closeall()
        if self._snowflake_conn:
            self._snowflake_conn.close()
        if self._mongo_client:
            self._mongo_client.close()
        logger.debug("All connections closed")
