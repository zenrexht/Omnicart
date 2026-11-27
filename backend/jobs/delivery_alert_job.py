"""
delivery_alert_job.py
---------------------
Background job that monitors delivery SLA compliance.

Rules (confirmed with user):
  - CONFIRMED → SHIPPED  must happen within 48h
  - SHIPPED   → DELIVERED: alert if 5 days past the estimated delivery deadline

Run hourly via APScheduler or cron.
"""

from datetime import datetime, timezone, timedelta
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from models import Order, OrderItem, OrderStatus, DeliveryStatus, StoreAlert


SLA_CONFIRMED_TO_SHIPPED_HOURS = 48
# Alert fires 5 days AFTER the estimated delivery deadline (not just 5 days after SHIPPED)
SLA_PAST_DELIVERY_DEADLINE_DAYS = 5
# Default assumed delivery time if no estimated date stored
DEFAULT_DELIVERY_DAYS = 3


async def run_delivery_alert_job(session: AsyncSession):
    now = datetime.now(timezone.utc)
    alerts_created = 0

    # --- Rule 1: CONFIRMED but no SHIPPED within 48h ---
    confirmed_limit = now - timedelta(hours=SLA_CONFIRMED_TO_SHIPPED_HOURS)
    stmt = (
        select(Order)
        .where(Order.order_status == OrderStatus.CONFIRMED)
        .where(Order.updated_at <= confirmed_limit)
    )
    result = await session.exec(stmt)
    late_confirmed = result.all()

    for order in late_confirmed:
        # Check no existing duplicate alert
        existing = await session.exec(
            select(StoreAlert).where(
                StoreAlert.order_id == order.id,
                StoreAlert.alert_type == "LATE_SHIPPING",
                StoreAlert.is_resolved == False
            )
        )
        if existing.first():
            continue

        # Get items to know which stores are involved
        items_res = await session.exec(
            select(OrderItem).where(OrderItem.order_id == order.id)
        )
        items = items_res.all()
        store_ids = set(i.store_id for i in items)

        for sid in store_ids:
            alert = StoreAlert(
                store_id=sid,
                order_id=order.id,
                alert_type="LATE_SHIPPING",
                description=(
                    f"Commande #{order.order_number} confirmée depuis plus de "
                    f"{SLA_CONFIRMED_TO_SHIPPED_HOURS}h sans passage en SHIPPED."
                ),
                severity="HIGH",
            )
            session.add(alert)
            alerts_created += 1

    # --- Rule 2: 5 days PAST the estimated delivery deadline without DELIVERED ---
    # Total: DEFAULT_DELIVERY_DAYS (3) + SLA_PAST_DELIVERY_DEADLINE_DAYS (5) = 8 days from SHIPPED
    cutoff_days = DEFAULT_DELIVERY_DAYS + SLA_PAST_DELIVERY_DEADLINE_DAYS
    shipped_limit = now - timedelta(days=cutoff_days)

    stmt2 = (
        select(Order)
        .where(Order.order_status == OrderStatus.SHIPPED)
        .where(Order.updated_at <= shipped_limit)
    )
    result2 = await session.exec(stmt2)
    late_shipped = result2.all()

    for order in late_shipped:
        existing = await session.exec(
            select(StoreAlert).where(
                StoreAlert.order_id == order.id,
                StoreAlert.alert_type == "LATE_DELIVERY",
                StoreAlert.is_resolved == False
            )
        )
        if existing.first():
            continue

        items_res = await session.exec(
            select(OrderItem).where(OrderItem.order_id == order.id)
        )
        items = items_res.all()
        store_ids = set(i.store_id for i in items)

        for sid in store_ids:
            alert = StoreAlert(
                store_id=sid,
                order_id=order.id,
                alert_type="LATE_DELIVERY",
                description=(
                    f"Commande #{order.order_number}: statut 'Livré' non reçu "
                    f"{SLA_PAST_DELIVERY_DEADLINE_DAYS} jours après le délai estimé "
                    f"({cutoff_days}j depuis expédition)."
                ),
                severity="HIGH",
            )
            session.add(alert)
            alerts_created += 1

    await session.commit()
    print(f"[delivery_alert_job] {alerts_created} alert(s) created.")
    return {"alerts_created": alerts_created}
