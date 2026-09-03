import asyncio
import sys
from pathlib import Path

# Add project root to python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import db
from app.services.push_notification_service import send_test_push

async def main():
    email = "team@swiftagents.org"
    user = await db.users.find_one({"email": email})
    if not user:
        return
        
    user_id = str(user.get("user_id") or user.get("_id"))
    
    result = await send_test_push(
        user_id=user_id,
        title="🔐 Live OTP Request",
        body="This is a live test: Your agent needs an OTP to log into a dashboard. Tap to enter the code."
    )
    print(f"Result: {result}")

if __name__ == "__main__":
    asyncio.run(main())
