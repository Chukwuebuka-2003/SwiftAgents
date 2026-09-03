import asyncio
import logging
from app.core.database import db
from app.core.encryption import encrypt, decrypt

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def run_backfill():
    count = 0
    skipped = 0
    async for config in db.stroll_configs.find({}):
        if "credentials" in config and config["credentials"] and "password" in config["credentials"]:
            pw = config["credentials"]["password"]
            if not pw:
                skipped += 1
                continue
            
            # Check if it's already encrypted
            is_encrypted = False
            try:
                # If decrypt works, it's encrypted
                decrypt(pw)
                is_encrypted = True
            except Exception:
                pass
                
            if not is_encrypted:
                encrypted_pw = encrypt(pw)
                await db.stroll_configs.update_one(
                    {"_id": config["_id"]},
                    {"$set": {"credentials.password": encrypted_pw}}
                )
                logger.info(f"Encrypted password for company: {config.get('company_id')}")
                count += 1
            else:
                skipped += 1
        else:
            skipped += 1
            
    logger.info(f"Backfill complete. Encrypted {count} passwords. Skipped {skipped}.")

if __name__ == "__main__":
    asyncio.run(run_backfill())
