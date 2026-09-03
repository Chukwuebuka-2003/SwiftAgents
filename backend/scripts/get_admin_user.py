import asyncio
import sys
import os
sys.path.append(os.getcwd())
from app.core.database import db

async def main():
    company = await db.companies.find_one({"id": "1e1bccc0-40a5-4700-a5e2-0dd55cddb75c"})
    if not company:
        print("Company not found")
        return
    for member in company.get("members", []):
        if member.get("role") == "admin":
            print("Admin user_id:", member.get("user_id"))
            return
    print("No admin found")

asyncio.run(main())
