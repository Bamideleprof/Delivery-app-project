import asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from app.config import get_settings  # This path is guaranteed to work
from app.core.security import hash_password # This path is guaranteed to work

async def reset_passwords():
    settings = get_settings()
    engine = create_async_engine(settings.DATABASE_URL)

    # We are using your app's exact hash function so the backend accepts it
    new_password = "Password123!"
    hashed = hash_password(new_password)

    async with engine.begin() as conn:
        # Update all your test accounts at once
        result = await conn.execute(
            text("""
                UPDATE users 
                SET password_hash = :hashed 
                WHERE phone IN (
                    '08137694126', '2348137694126', 
                    '08123456789', '2348123456789', 
                    '08114647989', '2348114647989'
                )
            """),
            {"hashed": hashed}
        )
        print(f"✅ Successfully updated {result.rowcount} accounts.")
        print(f"New Password: {new_password}")

    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(reset_passwords())