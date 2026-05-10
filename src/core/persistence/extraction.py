from datetime import datetime, UTC
from typing import Any, Dict, List, Optional
from src._config.singletons.mongo_client import get_extractions_collection

def upsert_extraction_data(url: str, data: Dict[str, Any]) -> None:
    """
    Stores or updates the raw extraction results for a website.
    """
    coll = get_extractions_collection()
    document = {
        "url": url,
        "extraction": data,
        "last_updated": datetime.now(UTC)
    }
    coll.update_one({"url": url}, {"$set": document}, upsert=True)

def get_extraction_by_url(url: str) -> Optional[Dict[str, Any]]:
    coll = get_extractions_collection()
    return coll.find_one({"url": url}, {"_id": 0})

def list_extractions(limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
    coll = get_extractions_collection()
    return list(coll.find({}, {"_id": 0}).skip(skip).limit(limit))

def delete_extraction(url: str) -> bool:
    coll = get_extractions_collection()
    result = coll.delete_one({"url": url})
    return result.deleted_count > 0
