"""
MongoDB Atlas Schema for OpenClaw Memory Stack
M0 Free Tier (512MB)

Run this script once after creating your MongoDB Atlas cluster:
    python mongodb_schema.py

Requires: pymongo
"""

import os
from pymongo import MongoClient
from pymongo.operations import IndexModel, ASCENDING, DESCENDING, TEXT


def get_mongo_client():
    """Create MongoDB client from environment variable."""
    uri = os.environ.get("MONGODB_URI")
    if not uri:
        raise ValueError("MONGODB_URI environment variable not set")
    return MongoClient(uri)


def create_schema():
    """Create collections and indexes for OpenClaw memory stack."""
    client = get_mongo_client()
    db = client["openclaw"]

    # artifacts: Build artifacts and outputs from BUILDER
    # Stores: Space Dockerfiles, app.py, requirements.txt, test results
    artifacts = db["artifacts"]
    artifacts.create_indexes([
        IndexModel([("name", ASCENDING)], unique=True),
        IndexModel([("space_name", ASCENDING)]),
        IndexModel([("created_at", DESCENDING)]),
    ])

    # deploy_history: Mirror of Neon deploy_history for quick lookups
    # Used by: BUILDER, doctor-space
    deploy_history = db["deploy_history"]
    deploy_history.create_indexes([
        IndexModel([("space_name", ASCENDING)]),
        IndexModel([("pr_number", ASCENDING)]),
        IndexModel([("status", ASCENDING)]),
        IndexModel([("created_at", DESCENDING)]),
    ])

    # task_results: Results from code-sandbox, media-worker, etc.
    # Stores: execution outputs, transcriptions, OCR results
    task_results = db["task_results"]
    task_results.create_indexes([
        IndexModel([("task_type", ASCENDING)]),
        IndexModel([("agent_id", ASCENDING)]),
        IndexModel([("created_at", DESCENDING)]),
        IndexModel([("task_type", ASCENDING), ("created_at", DESCENDING)]),
    ])

    print("MongoDB collections and indexes created successfully.")
    print(f"Database: openclaw")
    print(f"Collections: artifacts, deploy_history, task_results")

    # Verify collections
    for coll_name in ["artifacts", "deploy_history", "task_results"]:
        coll = db[coll_name]
        indexes = coll.list_indexes()
        print(f"\n{coll_name} indexes:")
        for idx in indexes:
            print(f"  - {idx['name']}: {idx['key']}")

    client.close()


if __name__ == "__main__":
    create_schema()
