import asyncio
import sys
import os
sys.path.append(os.getcwd())
from app.core.database import db
from app.core.cache import company_cache

async def main():
    ids = [
        "52414ba6-43d9-4379-a4e7-9e4bf4f41e38", 
        "1e1bccc0-40a5-4700-a5e2-0dd55cddb75c"
    ]
    res = await db.companies.update_many(
        {"id": {"$in": ids}},
        {"$set": {
            "subscription_tier": "none",
            "subscription_status": "inactive",
            "subscription_started_at": None,
            "billing_provider": None,
            "subscription_id": None,
            "customer_id": None
        }}
    )
    print("Matched:", res.matched_count, "Modified:", res.modified_count)
    
    try:
        keys = []
        for id_ in ids:
            keys.extend([k for k in company_cache._store.keys() if k.startswith(f"company:{id_}:")])
        for k in keys:
            await company_cache.delete(k)
    except Exception as e:
        pass

asyncio.run(main())
