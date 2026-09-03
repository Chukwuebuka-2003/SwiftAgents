"""
Seed script for the mobile test backend.

Populates SwiftAgentsMobileTestDB with realistic demo data:
  - 1 approved user (test@swiftagents.org, OTP: 123456)
  - 1 company ("App Test")
  - 3 unresolved tickets (pending/follow_up/awaiting_customer)
  - 2 resolved tickets
  - 4 non-escalated chats (show in resolved/chats section)
  - 1 pending OTP challenge
"""

import asyncio
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

# Force test database BEFORE any app imports
os.environ.setdefault("MONGO_DB_NAME", "SwiftAgentsMobileTestDB")

from app.core.database import db


def _id() -> str:
    return str(uuid4())


def _ticket_id() -> str:
    return str(uuid4())[:8].upper()


async def seed():
    print(f"🗄️  Target database: {db.name}")

    # ── wipe ────────────────────────────────────────────────────────
    for col in ("users", "companies", "email_tickets",
                "widget_conversations", "otp_challenges",
                "pending_registrations", "device_tokens"):
        await db[col].delete_many({})
    print("   Cleared existing data.")

    now = datetime.now(tz=timezone.utc)
    user_id = _id()
    company_id = _id()

    # ── 1. Approved registration ────────────────────────────────────
    await db.pending_registrations.insert_one({
        "company_email": "test@swiftagents.org",
        "status": "approved",
        "company_name": "App Test",
        "company_description": "Demo company for mobile app testing",
        "customer_size": "1-50",
        "token": _id(),
        "created_at": now - timedelta(days=7),
    })

    # ── 2. User ─────────────────────────────────────────────────────
    await db.users.insert_one({
        "user_id": user_id,
        "email": "test@swiftagents.org",
        "name": "Demo Admin",
        "picture": None,
        "google_id": None,
        "is_verified": True,
        "otp_code": None,
        "otp_expires": None,
        "last_otp_login_at": None,
        "created_at": now - timedelta(days=7),
        "updated_at": now,
    })

    # ── 3. Company ──────────────────────────────────────────────────
    await db.companies.insert_one({
        "id": company_id,
        "user_id": user_id,
        "name": "App Test",
        "email_slug": "app-test",
        "email_address": "app-test@swfty.email",
        "website": "https://swiftagents.org",
        "industry": "Technology",
        "company_size": "1-50",
        "country": "NG",
        "contact_email": "test@swiftagents.org",
        "logo_url": None,
        "company_type": "saas_finance",
        "onboarding_step": 3,
        "setup_complete": True,
        "description": "Demo company for mobile app testing",
        "brand_tone": "professional",
        "primary_language": "English",
        "subscription_tier": "pro",
        "subscription_status": "active",
        "subscription_started_at": now - timedelta(days=30),
        "members": [],
        "pending_invites": [],
        "created_at": now - timedelta(days=7),
        "updated_at": now,
    })

    # ── 4. Unresolved tickets ───────────────────────────────────────
    unresolved_tickets = [
        {
            "id": _ticket_id(),
            "company_id": company_id,
            "customer_email": "alice@example.com",
            "customer_name": "Alice Okonkwo",
            "subject": "Can't access my account after password reset",
            "status": "pending",
            "resolve_token": _id(),
            "unseen_count": 2,
            "messages": [
                {
                    "direction": "inbound",
                    "body_text": "Hi, I reset my password but now I can't log in at all. It keeps saying 'invalid credentials'. I've tried multiple times.",
                    "body_html": None,
                    "sender_email": "alice@example.com",
                    "message_id": None,
                    "timestamp": now - timedelta(hours=3),
                    "seen": False,
                },
                {
                    "direction": "inbound",
                    "body_text": "Update: I also tried the 'forgot password' flow again and I'm not receiving the reset email anymore.",
                    "body_html": None,
                    "sender_email": "alice@example.com",
                    "message_id": None,
                    "timestamp": now - timedelta(hours=1),
                    "seen": False,
                },
            ],
            "created_at": now - timedelta(hours=3),
            "updated_at": now - timedelta(hours=1),
        },
        {
            "id": _ticket_id(),
            "company_id": company_id,
            "customer_email": "bob.j@startup.io",
            "customer_name": "Bob Johnson",
            "subject": "API rate limit hit — need increase",
            "status": "follow_up",
            "resolve_token": _id(),
            "unseen_count": 1,
            "messages": [
                {
                    "direction": "inbound",
                    "body_text": "We're getting 429 errors on the /api/v1/data endpoint. Our usage has grown and we need a higher rate limit for our Pro plan.",
                    "body_html": None,
                    "sender_email": "bob.j@startup.io",
                    "message_id": None,
                    "timestamp": now - timedelta(days=1, hours=5),
                    "seen": True,
                },
                {
                    "direction": "outbound",
                    "body_text": "Hi Bob, thanks for reaching out. I've escalated this to our infrastructure team. Could you share your API key prefix so we can look into your current tier?",
                    "body_html": None,
                    "sender_email": "app-test@swfty.email",
                    "message_id": f"<{_id()}@swfty.email>",
                    "timestamp": now - timedelta(days=1, hours=2),
                    "seen": True,
                },
                {
                    "direction": "inbound",
                    "body_text": "Sure, the key starts with sk_live_8xKm. Our account email is bob.j@startup.io. Thanks for the quick response!",
                    "body_html": None,
                    "sender_email": "bob.j@startup.io",
                    "message_id": None,
                    "timestamp": now - timedelta(hours=18),
                    "seen": False,
                },
            ],
            "created_at": now - timedelta(days=1, hours=5),
            "updated_at": now - timedelta(hours=18),
        },
        {
            "id": _ticket_id(),
            "company_id": company_id,
            "customer_email": "chioma@finpay.ng",
            "customer_name": "Chioma Eze",
            "subject": "Webhook delivery failures since yesterday",
            "status": "awaiting_customer",
            "resolve_token": _id(),
            "unseen_count": 0,
            "messages": [
                {
                    "direction": "inbound",
                    "body_text": "Our webhook endpoint hasn't received any events since around 2pm yesterday. We checked our server logs and there are no incoming requests at all.",
                    "body_html": None,
                    "sender_email": "chioma@finpay.ng",
                    "message_id": None,
                    "timestamp": now - timedelta(days=1),
                    "seen": True,
                },
                {
                    "direction": "outbound",
                    "body_text": "Hi Chioma, I can see your webhook URL is returning 502 on our side. Could you confirm the endpoint URL and check if your server is healthy? The URL we have on file is https://api.finpay.ng/hooks/swift.",
                    "body_html": None,
                    "sender_email": "app-test@swfty.email",
                    "message_id": f"<{_id()}@swfty.email>",
                    "timestamp": now - timedelta(hours=20),
                    "seen": True,
                },
            ],
            "created_at": now - timedelta(days=1),
            "updated_at": now - timedelta(hours=20),
        },
    ]
    if unresolved_tickets:
        await db.email_tickets.insert_many(unresolved_tickets)

    # ── 5. Resolved tickets ─────────────────────────────────────────
    resolved_tickets = [
        {
            "id": _ticket_id(),
            "company_id": company_id,
            "customer_email": "david@techcorp.com",
            "customer_name": "David Chen",
            "subject": "Billing discrepancy on March invoice",
            "status": "resolved",
            "resolve_token": _id(),
            "unseen_count": 0,
            "messages": [
                {
                    "direction": "inbound",
                    "body_text": "I was charged twice for the same subscription period in March. Order IDs: #ORD-4421 and #ORD-4422.",
                    "body_html": None,
                    "sender_email": "david@techcorp.com",
                    "message_id": None,
                    "timestamp": now - timedelta(days=5),
                    "seen": True,
                },
                {
                    "direction": "outbound",
                    "body_text": "Hi David, you're right — there was a duplicate charge. We've issued a full refund for #ORD-4422. It should reflect in 3-5 business days.",
                    "body_html": None,
                    "sender_email": "app-test@swfty.email",
                    "message_id": f"<{_id()}@swfty.email>",
                    "timestamp": now - timedelta(days=5, hours=-4),
                    "seen": True,
                },
                {
                    "direction": "inbound",
                    "body_text": "Got the refund. Thanks for the quick resolution!",
                    "body_html": None,
                    "sender_email": "david@techcorp.com",
                    "message_id": None,
                    "timestamp": now - timedelta(days=3),
                    "seen": True,
                },
            ],
            "created_at": now - timedelta(days=5),
            "updated_at": now - timedelta(days=3),
        },
        {
            "id": _ticket_id(),
            "company_id": company_id,
            "customer_email": "fatima@designhub.co",
            "customer_name": "Fatima Al-Rashid",
            "subject": "Feature request: dark mode for widget",
            "status": "resolved",
            "resolve_token": _id(),
            "unseen_count": 0,
            "messages": [
                {
                    "direction": "inbound",
                    "body_text": "Would it be possible to add a dark mode option for the chat widget? Our site uses a dark theme and the white widget looks out of place.",
                    "body_html": None,
                    "sender_email": "fatima@designhub.co",
                    "message_id": None,
                    "timestamp": now - timedelta(days=10),
                    "seen": True,
                },
                {
                    "direction": "outbound",
                    "body_text": "Great news Fatima! We just shipped dark mode support. You can enable it by adding `data-theme=\"dark\"` to your widget embed code.",
                    "body_html": None,
                    "sender_email": "app-test@swfty.email",
                    "message_id": f"<{_id()}@swfty.email>",
                    "timestamp": now - timedelta(days=4),
                    "seen": True,
                },
            ],
            "created_at": now - timedelta(days=10),
            "updated_at": now - timedelta(days=4),
        },
    ]
    if resolved_tickets:
        await db.email_tickets.insert_many(resolved_tickets)

    # ── 6. Non-escalated chats (resolved section) ───────────────────
    chats = [
        {
            "id": _id(),
            "session_id": _id(),
            "company_id": company_id,
            "escalated": False,
            "seen": True,
            "messages": [
                {"role": "user", "content": "How do I upgrade my plan?", "timestamp": (now - timedelta(hours=6)).isoformat()},
                {"role": "assistant", "content": "You can upgrade from Settings → Billing. Would you like me to walk you through it?", "timestamp": (now - timedelta(hours=6, minutes=-1)).isoformat()},
                {"role": "user", "content": "No that's fine, found it. Thanks!", "timestamp": (now - timedelta(hours=6, minutes=-2)).isoformat()},
            ],
            "created_at": now - timedelta(hours=6),
            "updated_at": now - timedelta(hours=6, minutes=-2),
        },
        {
            "id": _id(),
            "session_id": _id(),
            "company_id": company_id,
            "escalated": False,
            "seen": True,
            "messages": [
                {"role": "user", "content": "What payment methods do you accept?", "timestamp": (now - timedelta(days=2)).isoformat()},
                {"role": "assistant", "content": "We accept Visa, Mastercard, and bank transfers. For African regions we also support mobile money via PalmPay.", "timestamp": (now - timedelta(days=2, minutes=-1)).isoformat()},
            ],
            "created_at": now - timedelta(days=2),
            "updated_at": now - timedelta(days=2, minutes=-1),
        },
        {
            "id": _id(),
            "session_id": _id(),
            "company_id": company_id,
            "escalated": False,
            "seen": False,
            "messages": [
                {"role": "user", "content": "Is there an API for sending messages programmatically?", "timestamp": (now - timedelta(hours=2)).isoformat()},
                {"role": "assistant", "content": "Yes! Check out our REST API docs at docs.swiftagents.org/api. You'll need an API key from your dashboard.", "timestamp": (now - timedelta(hours=2, minutes=-1)).isoformat()},
                {"role": "user", "content": "Perfect, and what's the rate limit?", "timestamp": (now - timedelta(hours=2, minutes=-2)).isoformat()},
                {"role": "assistant", "content": "The default rate limit is 60 requests per minute on the Basic plan, and 300/min on Pro. You can view your current limits in Settings → API.", "timestamp": (now - timedelta(hours=2, minutes=-3)).isoformat()},
            ],
            "created_at": now - timedelta(hours=2),
            "updated_at": now - timedelta(hours=2, minutes=-3),
        },
        {
            "id": _id(),
            "session_id": _id(),
            "company_id": company_id,
            "escalated": False,
            "seen": True,
            "messages": [
                {"role": "user", "content": "Hi, I need help connecting my Shopify store", "timestamp": (now - timedelta(days=3)).isoformat()},
                {"role": "assistant", "content": "Sure! Go to Integrations → Shopify and paste your store URL. I'll walk you through the OAuth flow.", "timestamp": (now - timedelta(days=3, minutes=-1)).isoformat()},
                {"role": "user", "content": "Done, it's connected now. That was easy!", "timestamp": (now - timedelta(days=3, minutes=-5)).isoformat()},
            ],
            "created_at": now - timedelta(days=3),
            "updated_at": now - timedelta(days=3, minutes=-5),
        },
    ]
    if chats:
        await db.widget_conversations.insert_many(chats)

    # ── 7. Pending OTP challenge ────────────────────────────────────
    await db.otp_challenges.insert_one({
        "id": f"otp_{_id()[:8]}",
        "company_id": company_id,
        "user_id": user_id,
        "status": "pending",
        "otp_value": None,
        "screenshot_url": None,
        "login_url": "https://dashboard.stripe.com/login",
        "created_at": now,
        "answered_at": None,
        "expires_at": now + timedelta(days=365),  # stays pending for demo
    })

    # ── done ────────────────────────────────────────────────────────
    print()
    print("✅ Seed complete!")
    print()
    print("  📧 Demo account:  test@swiftagents.org")
    print("  🔑 OTP code:      123456")
    print(f"  🏢 Company:       App Test (id={company_id})")
    print(f"  👤 User ID:       {user_id}")
    print()
    print(f"  📬 Unresolved tickets: {len(unresolved_tickets)}")
    print(f"  ✅ Resolved tickets:   {len(resolved_tickets)}")
    print(f"  💬 Chats:              {len(chats)}")
    print(f"  🔐 OTP challenges:     1")
    print()


if __name__ == "__main__":
    asyncio.run(seed())
