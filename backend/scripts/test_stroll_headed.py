import asyncio
import logging
from datetime import datetime, timezone
import argparse
import sys
import os
import getpass

# Adjust path so we can import from app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.async_api import async_playwright
from app.core.database import db
from app.services import stroll_service
from app.models.stroll_models import StrollConfig, StrollCredentials, OTPHandlingConfig

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

async def init_headed_browser():
    """Monkeypatch browser initialization to be headed (non-headless)."""
    pw = await async_playwright().start()
    stroll_service._browser = await pw.chromium.launch(headless=False, slow_mo=500)
    logging.info("Playwright browser initialized in non-headless mode (slow_mo=500ms)")

# Replace the default headless init with our headed one
stroll_service.init_browser = init_headed_browser

async def otp_poller():
    """Polls the DB for an OTP challenge and prompts the user in the CLI."""
    while True:
        try:
            # Find a pending challenge
            challenge = await db.otp_challenges.find_one({"status": "pending"})
            if challenge:
                print("\n" + "="*60)
                print(f"🔐 OTP Challenge Detected for URL: {challenge.get('login_url')}")
                if challenge.get('screenshot_url'):
                    print(f"📸 Screenshot uploaded to: {challenge.get('screenshot_url')}")
                
                # Use a separate thread to not block the asyncio event loop while waiting for input
                otp_value = await asyncio.to_thread(input, "\n👉 Please enter the OTP manually: ")
                
                await db.otp_challenges.update_one(
                    {"id": challenge["id"]},
                    {
                        "$set": {
                            "status": "answered",
                            "otp_value": otp_value,
                            "answered_at": datetime.now(tz=timezone.utc),
                        }
                    }
                )
                print("✅ OTP submitted to database. Agent should resume shortly.")
                print("="*60 + "\n")
                
                # Sleep to give the agent time to process the response before polling again
                await asyncio.sleep(5)
        except asyncio.CancelledError:
            break
        except Exception as e:
            logging.error(f"OTP Poller Error: {e}")
        
        await asyncio.sleep(2)

async def main():
    parser = argparse.ArgumentParser(description="Test Stroll Agent in Headed Mode")
    parser.add_argument("--url", default="https://reader.seren.guru/login", help="Dashboard Login URL")
    parser.add_argument("--email", default="abdulabiola21@gmail.com", help="Login Email for target dashboard")
    parser.add_argument("--db-email", default="otonte@serendptai.com", help="Email of the company owner in SwiftAgents DB")
    parser.add_argument("--password", help="Login Password")
    args = parser.parse_args()

    print(f"Testing Stroll Agent against {args.url} with email {args.email}")
    password = args.password
    if not password:
        password = getpass.getpass(prompt='Enter password for account (press enter to use dummy): ')
    if not password:
        password = "dummy_password_123!"

    # Initialize the headed browser
    await stroll_service.init_browser()

    # Fetch real user and company ID using db-email
    user = await db.users.find_one({"email": args.db_email})
    if not user:
        print(f"❌ DB User {args.db_email} not found in DB")
        return
        
    company = await db.companies.find_one({"user_id": user["user_id"]})
    if not company:
        print(f"❌ No company found for DB user {args.db_email}")
        return
        
    company_id = company["id"]
    print(f"✅ Using real company ID: {company_id} for {company['name']}")
    
    # Configure the stroll to use username/password + OTP
    config = StrollConfig(
        company_id=company_id,
        dashboard_url="https://reader.seren.guru",
        credentials=StrollCredentials(
            login_url=args.url,
            username=args.email,
            password=password,
        ),
        otp_handling=OTPHandlingConfig(
            enabled=True,
            notify_user_id=user["user_id"]
        ),
        max_pages=30  # Increased limit so agent can fully explore the dashboard
    )

    # Start the background task that listens for OTP requests
    poller_task = asyncio.create_task(otp_poller())

    print("\n🚀 Starting Stroll Agent...\n")
    try:
        version = await stroll_service.run_stroll(company_id, config)
        print(f"\n🏁 Stroll finished with status: {version.status}")
        print(f"📊 Pages mapped: {len(version.graph.nodes)}")
        
        # Save to real DB
        await db.stroll_versions.insert_one(version.model_dump(exclude_none=True))
        print("💾 Stroll version successfully saved to database!")
        
    except Exception as e:
        print(f"❌ Stroll encountered an error: {e}")
    finally:
        poller_task.cancel()
        await stroll_service.close_browser()

if __name__ == "__main__":
    asyncio.run(main())
