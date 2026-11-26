# backend/fix_pending.py
import asyncio
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models.wallet import Wallet

async def clear_all_pending():
    print("🚀 Starting to clear ALL stuck pending balances...")
    
    async with AsyncSessionLocal() as db:
        # Find all wallets that have ANY pending balance left
        result = await db.execute(
            select(Wallet).where(Wallet.pending_balance > 0)
        )
        wallets = result.scalars().all()
        
        if not wallets:
            print("✅ No pending balances found. Everything is already settled!")
            return

        print(f"Found {len(wallets)} wallets with stuck pending money.")
        
        for wallet in wallets:
            amount = wallet.pending_balance
            wallet.available_balance += amount
            wallet.pending_balance = 0
            
            await db.commit()
            print(f"✅ Moved ₦{amount} from Pending to Available for User ID: {wallet.user_id}")
            
        print(f"\n🎉 Done! Cleared pending balances for {len(wallets)} wallets.")

if __name__ == "__main__":
    asyncio.run(clear_all_pending())