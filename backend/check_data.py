import asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from app.config import get_settings

async def check():
    settings = get_settings()
    engine = create_async_engine(settings.DATABASE_URL)
    async with engine.begin() as conn:
        # 1. Count users
        result = await conn.execute(text("SELECT COUNT(*) FROM users"))
        print(f"Total users in DB: {result.scalar()}")
        
        # 2. Find users with that phone
        result = await conn.execute(text("""
            SELECT id, phone, full_name, created_at 
            FROM users 
            WHERE phone IN ('08137694126', '2348137694126')
        """))
        print("\n--- Users with phone 08137694126 ---")
        for row in result:
            print(f"  id={row[0][:8]}... phone={row[1]} name={row[2]} created={row[3]}")
        
        # 3. Count orders and check which user they belong to
        result = await conn.execute(text("""
            SELECT buyer_id, COUNT(*) as order_count 
            FROM orders 
            GROUP BY buyer_id
        """))
        print("\n--- Orders by buyer ---")
        for row in result:
            print(f"  buyer_id={row[0][:8]}... orders={row[1]}")
        
        # 4. Check wallets
        result = await conn.execute(text("SELECT COUNT(*) FROM wallets"))
        print(f"\nTotal wallets: {result.scalar()}")
        
        # 5. Check transactions
        result = await conn.execute(text("SELECT COUNT(*) FROM transactions"))
        print(f"Total transactions: {result.scalar()}")

    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(check())