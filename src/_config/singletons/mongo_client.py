from typing import Optional
from pymongo import MongoClient
from pymongo.collection import Collection

from src._config.config import get_settings


_client: Optional[MongoClient] = None


def get_mongo_client() -> MongoClient:
    global _client
    if _client is None:
        settings = get_settings()
        _client = MongoClient(settings.mongo_uri)
    return _client


def get_jobs_collection() -> Collection:
    client = get_mongo_client()
    settings = get_settings()
    db = client[settings.mongo_db_name]
    coll = db.get_collection("jobs")
    # ensure index on job_id
    try:
        coll.create_index("job_id", unique=True)
    except Exception:
        pass
    return coll

def get_extractions_collection() -> Collection:
    client = get_mongo_client()
    settings = get_settings()
    db = client[settings.mongo_db_name]
    coll = db.get_collection("extractions")
    try:
        coll.create_index("url", unique=True)
    except Exception:
        pass
    return coll

def get_analyses_collection() -> Collection:
    client = get_mongo_client()
    settings = get_settings()
    db = client[settings.mongo_db_name]
    coll = db.get_collection("analyses")
    try:
        coll.create_index("url", unique=True)
    except Exception:
        pass
    return coll
