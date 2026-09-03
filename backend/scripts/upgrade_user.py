import asyncio
from datetime import datetime, timezone
import sys
import os

# Ensure the parent directory is in sys.path so we can import app modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import db

async def upgrade_user(user_id: str, tier: str = "enterprise"):
    print(f"Finding companies for user_id: {user_id}")
    companies = await db.companies.find({"user_id": user_id}).to_list(length=100)
    
    if not companies:
        print(f"No companies found for user_id: {user_id}")
        # Optionally, check if the user even exists
        user = await db.users.find_one({"user_id": user_id})
        if user:
            print("User exists in the database but currently owns no companies.")
        else:
            print("User does not exist in the basic users collection either.")
        return
        
    for company in companies:
        print(f"Updating company '{company.get('name')}' (ID: {company.get('id')}) to tier: {tier}")
        result = await db.companies.update_one(
            {"_id": company["_id"]},
            {
                "$set": {
                    "subscription_tier": tier,
                    "subscription_status": "active",
                    "subscription_started_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        print(f"Modified {result.modified_count} document(s).")
        
    print("Upgrade complete.")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Upgrade a user's subscription tier.")
    parser.add_argument("user_id", type=str, nargs="?", default="fb90eaf3-2060-4940-9b3e-220ebce4671c", help="The user_id to upgrade")
    parser.add_argument("--tier", type=str, default="enterprise", choices=["basic", "pro", "enterprise"], help="The subscription tier to set")
    args = parser.parse_args()
    
    asyncio.run(upgrade_user(args.user_id, args.tier))
