import asyncio
import os
from datetime import datetime, timezone
import sys

# Add parent dir to path to import backend modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlmodel import Session, select, col
from backend.models import Order, OrderStatus, User, Store, Dispute
from backend.database import engine

async def release_funds():
    """
    Check orders delivered > 3 days ago (tacit_validation_at < NOW)
    Ensure no OPEN disputes exist.
    Release funds to wallets.
    """
    print(f"[{datetime.now()}] Starting Auto-Release Job...")
    
    with Session(engine) as session:
        now = datetime.now(timezone.utc)
        
        # 1. Find eligible orders
        # Status = DELIVERED or COMPLETED? 
        # Usually funds held until 'tacit_validation_at' passed.
        # And funds_released = False
        
        statement = select(Order).where(
            Order.funds_released == False,
            col(Order.tacit_validation_at) <= now,
            # We assume 'DELIVERED' status sets the timer. 
            # But maybe status changed to COMPLETED manually?
            # Let's trust tacit_validation_at.
        )
        
        orders = session.exec(statement).all()
        print(f"Found {len(orders)} orders eligible for release.")
        
        for order in orders:
            # 2. Check for Disputes
            # If any dispute is OPEN/RETURN_REQUESTED, do not release.
            dispute_query = select(Dispute).where(
                Dispute.order_id == order.id,
                col(Dispute.status).in_(["OPEN", "RETURN_REQUESTED"])
            )
            existing_dispute = session.exec(dispute_query).first()
            
            if existing_dispute:
                print(f"Skipping Order {order.order_number}: Open Dispute.")
                continue
                
            # 3. Release Funds
            splits = order.payment_splits or {}
            transfers = splits.get("transfers", [])
            
            if not transfers:
                print(f"Order {order.order_number}: No transfers found. Marking released.")
                order.funds_released = True
                session.add(order)
                continue
                
            print(f"Releasing funds for Order {order.order_number}...")
            
            for transfer in transfers:
                uid = transfer.get("user_id")
                amt = transfer.get("amount", 0.0)
                
                if amt > 0:
                    user = session.get(User, uid)
                    if user:
                        user.wallet_balance += amt
                        session.add(user)
                        print(f"  -> {amt} to User {uid}")
            
            # Update Order
            order.funds_released = True
            order.order_status = OrderStatus.COMPLETED # Auto-complete
            if not splits.get("status"):
                 splits["status"] = "FUNDS_RELEASED"
            else:
                 splits["status_history"] = splits.get("status_history", []) + ["FUNDS_RELEASED"]
                 
            order.payment_splits = splits
            session.add(order)
            
        session.commit()
        print("Job Finished.")

if __name__ == "__main__":
    # If running as script
    asyncio.run(release_funds())
