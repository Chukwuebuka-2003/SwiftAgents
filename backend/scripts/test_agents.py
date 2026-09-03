import asyncio
import os
import sys
import uuid
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the parent directory to sys.path so we can import app modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import db
from app.services import anthropic_agent_service, gemini_agent_service, openrouter_agent_service

async def test_agents():
    print("Initializing test sequence for AI agents...")
    
    # 1. Grab a test company from DB
    company = await db.companies.find_one({})
    if not company:
        print("No companies found in database. Using a dummy company_id.")
        company_id = "test-company-id-123"
    else:
        company_id = company.get("id")
        print(f"Using test company_id: {company_id} ({company.get('name', 'Unknown')})")

    # Generate a unique session ID for this test run
    session_id = f"test-session-{uuid.uuid4().hex[:8]}"
    test_message = "Hello! Please reply with a short confirmation message that you are working, along with your model name if you know it."

    print(f"\nTest Message: '{test_message}'")
    print(f"Session ID: {session_id}\n")

    # ==========================================
    # 1. Test Anthropic (Claude)
    # ==========================================
    print("="*50)
    print("1. Testing Anthropic Agent")
    print("="*50)
    try:
        print("Sending request to Anthropic...")
        res = await anthropic_agent_service.chat(company_id, session_id, test_message)
        print("\n✅ Anthropic Success!")
        print("-" * 20)
        print(f"Reply: {res.get('reply')}")
    except Exception as e:
        print(f"\n❌ Anthropic FAILED: {type(e).__name__} - {e}")

    # ==========================================
    # 2. Test Gemini
    # ==========================================
    print("\n" + "="*50)
    print("2. Testing Gemini Agent")
    print("="*50)
    try:
        print("Sending request to Gemini...")
        res = await gemini_agent_service.chat(company_id, session_id, test_message)
        print("\n✅ Gemini Success!")
        print("-" * 20)
        print(f"Reply: {res.get('reply')}")
    except Exception as e:
        print(f"\n❌ Gemini FAILED: {type(e).__name__} - {e}")

    # ==========================================
    # 3. Test OpenRouter
    # ==========================================
    print("\n" + "="*50)
    print("3. Testing OpenRouter Agent")
    print("="*50)
    try:
        print("Sending request to OpenRouter...")
        res = await openrouter_agent_service.chat(company_id, session_id, test_message)
        print("\n✅ OpenRouter Success!")
        print("-" * 20)
        print(f"Reply: {res.get('reply')}")
    except Exception as e:
        print(f"\n❌ OpenRouter FAILED: {type(e).__name__} - {e}")

    print("\n" + "="*50)
    print("Test sequence complete.")

if __name__ == "__main__":
    asyncio.run(test_agents())
