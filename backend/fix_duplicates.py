# fix_duplicates.py
import asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from app.config import get_settings

async def fix():
    settings = get_settings()
    engine = create_async_engine(settings.DATABASE_URL)
    async with engine.begin() as conn:
        # Delete the empty duplicate account created on Nov 6th
        # We are targeting the specific ID we found in the output
        query = text("DELETE FROM users WHERE id LIKE '8b850ca2%'")
        result = await conn.execute(query)
        print(f"✅ Deleted {result.rowcount} duplicate empty account(s).")
        
        # Verify what's left
        res = await conn.execute(text("SELECT id, phone, full_name FROM users WHERE phone IN ('08137694126', '2348137694126')"))
        print("\nRemaining accounts for this phone:")
        for row in res:
            print(f"  - ID: {row[0]}, Phone: {row[1]}, Name: {row[2]}")
            
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(fix())