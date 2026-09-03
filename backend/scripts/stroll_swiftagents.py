import asyncio
import sys
from pathlib import Path

# Add project root to python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import db
from app.services.stroll_service import run_stroll
from app.models.stroll_models import StrollConfig, OTPHandlingConfig

async def main():
    email = "team@swiftagents.org"
    print(f"Finding user {email}...")
    
    # 1. Get User
    user = await db.users.find_one({"email": email})
    if not user:
        print(f"User {email} not found")
        return
    
    user_id = user.get("user_id") or user.get("_id")
    print(f"Found user_id: {user_id}")
    
    # 2. Get Company
    company = await db.companies.find_one({"user_id": str(user_id)})
    if not company:
        print("Company for user not found")
        return
        
    company_id = company["id"]
    print(f"Found company {company_id} for user {user_id}")
    
    # 3. Get or Create Config
    config_dict = await db.stroll_configs.find_one({"company_id": company_id})
    if not config_dict:
        print("No existing stroll config found. Creating default one.")
        config = StrollConfig(
            company_id=company_id,
            dashboard_url="https://swiftagents.org/login",
            sandbox_mode=False,
            max_pages=50
        )
    else:
        config = StrollConfig(**config_dict)
    
    # 4. Enable push notification challenge system
    config.otp_handling = OTPHandlingConfig(
        enabled=True,
        notify_user_id=str(user_id)
    )
    
    # 4.5 Inject test credentials to force form_login strategy and trigger OTP
    from app.models.stroll_models import StrollCredentials
    if not config.credentials:
        config.credentials = StrollCredentials()
    config.credentials.username = email
    config.credentials.password = ""

    
    print(f"Stroll Config updated with OTP push notifications for user {user_id}.")
    
    # Save the config
    await db.stroll_configs.update_one(
        {"company_id": company_id},
        {"$set": config.model_dump(exclude_unset=True)},
        upsert=True
    )
    
    # 5. Run stroll
    print(f"Running stroll for {email} (company: {company_id})...")
    version = await run_stroll(company_id, config)
    print(f"Stroll completed with status: {version.status} (version id: {version.id})")

if __name__ == "__main__":
    asyncio.run(main())
