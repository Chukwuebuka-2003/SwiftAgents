import os
import sys
import asyncio
import logging
import httpx
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
from dateutil.relativedelta import relativedelta

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://serendpt:w3.f0ll0w.bl1ndly@cluster0.7furj2o.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0")
    client = AsyncIOMotorClient(MONGO_URI)
    db = client["SwiftAgentsDB"]
    
    # Mapping to get catalog product ID from tier
    # (Copied from bachs_billing_service)
    product_map = {
        "startup": settings.BACHS_PRODUCT_STARTUP,
        "business": settings.BACHS_PRODUCT_BUSINESS,
        "enterprise": settings.BACHS_PRODUCT_ENTERPRISE,
    }
    
    api_url = getattr(settings, "BACHS_API_URL", "https://api.bachs.io/v1")
    api_key = settings.BACHS_API_KEY
    
    if not api_key:
        logger.error("BACHS_API_KEY is not set. Exiting.")
        return

    now = datetime.now(timezone.utc)
    
    # Find all used discounts that have a duration, are not reverted yet
    cursor = db.bachs_discounts.find({
        "is_used": True,
        "is_reverted": False,
        "duration_months": {"$gt": 0}
    })
    
    discounts = await cursor.to_list(100)
    logger.info(f"Found {len(discounts)} active discounts to check for expiration.")
    
    async with httpx.AsyncClient() as http_client:
        for discount in discounts:
            used_at = discount.get("used_at")
            if not used_at:
                continue
                
            # Make sure used_at is UTC aware
            if used_at.tzinfo is None:
                used_at = used_at.replace(tzinfo=timezone.utc)
                
            duration = discount.get("duration_months", 0)
            expiry_date = used_at + relativedelta(months=duration)
            
            if now >= expiry_date:
                # Expired! We need to revert the subscription.
                sub_id = discount.get("subscription_id")
                target_tier = discount.get("target_tier")
                
                if not sub_id:
                    logger.warning(f"Discount {discount['code']} is expired but has no subscription_id attached.")
                    # Mark reverted so we don't keep trying
                    await db.bachs_discounts.update_one({"_id": discount["_id"]}, {"$set": {"is_reverted": True}})
                    continue
                    
                # Determine the catalog product ID
                catalog_product_id = product_map.get(target_tier)
                if not catalog_product_id:
                    # Try to fetch company to get current tier if target_tier was 'all'
                    company = await db.companies.find_one({"id": discount.get("company_id")})
                    if company:
                        catalog_product_id = product_map.get(company.get("subscription_tier"))
                        
                if not catalog_product_id:
                    logger.error(f"Cannot determine catalog product ID for discount {discount['code']}. target_tier: {target_tier}")
                    continue
                    
                # Send PATCH to Bachs to revert price
                logger.info(f"Reverting subscription {sub_id} to catalog product {catalog_product_id}...")
                
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "product_id": catalog_product_id
                }
                
                resp = await http_client.patch(
                    f"{api_url}/subscriptions/{sub_id}",
                    headers=headers,
                    json=payload
                )
                
                if resp.status_code in (200, 201):
                    logger.info(f"Successfully reverted subscription {sub_id} to regular price.")
                    await db.bachs_discounts.update_one({"_id": discount["_id"]}, {"$set": {"is_reverted": True}})
                else:
                    logger.error(f"Failed to revert subscription {sub_id}. Status: {resp.status_code}, Body: {resp.text}")

    logger.info("Finished reverting expired discounts.")
    client.close()

if __name__ == "__main__":
    asyncio.run(main())
