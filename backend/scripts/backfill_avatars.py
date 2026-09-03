import asyncio
import sys
import os
from pathlib import Path

# Add the project root to sys.path so we can import app
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import db
from app.core.utils import get_random_avatar

async def run_backfill():
    print("Starting chat avatar backfill...")
    
    # Backfill widget_conversations
    chats = db.widget_conversations.find({"avatar": {"$exists": False}})
    chat_count = 0
    async for chat in chats:
        avatar = get_random_avatar()
        await db.widget_conversations.update_one(
            {"_id": chat["_id"]},
            {"$set": {"avatar": avatar}}
        )
        chat_count += 1
    
    print(f"Backfilled {chat_count} widget_conversations.")
    
    # Backfill email_tickets
    tickets = db.email_tickets.find({"avatar": {"$exists": False}})
    ticket_count = 0
    async for ticket in tickets:
        # Check if it has a chat_session_id
        avatar = None
        if ticket.get("chat_session_id"):
            chat = await db.widget_conversations.find_one({"session_id": ticket["chat_session_id"]})
            if chat and "avatar" in chat:
                avatar = chat["avatar"]
        
        if not avatar:
            avatar = get_random_avatar()
            
        await db.email_tickets.update_one(
            {"_id": ticket["_id"]},
            {"$set": {"avatar": avatar}}
        )
        ticket_count += 1
        
    print(f"Backfilled {ticket_count} email_tickets.")
    print("Backfill complete.")

if __name__ == "__main__":
    asyncio.run(run_backfill())
