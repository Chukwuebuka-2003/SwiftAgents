import asyncio
import sys
import os
sys.path.append(os.getcwd())
from app.core.database import db

async def main():
    companies = await db.companies.find({}).to_list(None)
    for company in companies:
        for member in company.get("members", []):
            if member.get("role") == "admin":
                print("Company:", company.get("name"), "ID:", company.get("id"))
                print("Admin user_id:", member.get("user_id"))
                return
    print("No admin found anywhere")

asyncio.run(main())
