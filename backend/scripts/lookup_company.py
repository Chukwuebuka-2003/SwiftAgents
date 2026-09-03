import asyncio
import sys
import os
sys.path.append(os.getcwd())
from app.core.database import db

async def main():
    docs = await db.companies.find({}).to_list(None)
    for doc in docs:
        if "swiftagents.org" in str(doc).lower():
            print(doc.get("id"), doc.get("name"), doc.get("email_slug"))

asyncio.run(main())
