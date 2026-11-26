# backend/fix_totals.py
import asyncio
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models.wallet import Wallet

async def sync_totals():
    print("🔍 Recalculating Lifetime Earnings...\n")
    
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Wallet))
        wallets = result.scalars().all()
        
        for wallet in wallets:
            # Total earned should be Available + Pending (since there are no withdrawals yet)
            expected_total = wallet.available_balance + wallet.pending_balance
            
            if wallet.total_earned != expected_total:
                print(f"🔧 Fixing Wallet: {wallet.id}")
                print(f"   Old Total: ₦{wallet.total_earned}")
                print(f"   New Total: ₦{expected_total}")
                print(f"   (Available: ₦{wallet.available_balance} + Pending: ₦{wallet.pending_balance})\n")
                
                wallet.total_earned = expected_total
                await db.commit()
        
        print("🎉 Done! All wallet totals are now mathematically correct.")

if __name__ == "__main__":
    asyncio.run(sync_totals())