"""Dispute auto-escalation job.

Run hourly to auto-escalate disputes where the seller hasn't responded
within the seller_deadline (default 3 days).

Rules:
  - OPEN + seller_deadline passed + no seller_response → auto-refund client
  - Escalation is non-blocking; errors are logged but don't crash the scheduler.
"""
import logging
from datetime import datetime, timezone

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from models import Dispute, Order, OrderStatus
from services.wallet_service import refund_to_client

logger = logging.getLogger(__name__)


async def run_dispute_escalation_job(session: AsyncSession):
    """Auto-refund clients when seller hasn't responded to a dispute within the deadline."""
    now_naive = datetime.utcnow()

    # OPEN disputes where seller_deadline has passed and no response yet
    stmt = select(Dispute).where(
        Dispute.status == "OPEN",
        Dispute.seller_responded_at == None,
        Dispute.seller_deadline != None,
    )
    result = await session.exec(stmt)
    candidates = result.all()

    escalated = []

    for dispute in candidates:
        deadline = dispute.seller_deadline
        # Normalise to naive
        if deadline and deadline.tzinfo:
            deadline = deadline.replace(tzinfo=None)
        if deadline is None or deadline > now_naive:
            continue  # Not expired yet

        try:
            order = await session.get(Order, dispute.order_id)
            if not order or order.funds_released:
                continue

            # Auto-refund full amount to client
            refund_amount = order.total_amount or 0.0
            await refund_to_client(
                session=session,
                order=order,
                amount=refund_amount,
                note=f"Remboursement automatique — vendeur n'a pas répondu au litige #{dispute.id[:8]}"
            )

            # Close dispute + update order
            dispute.status       = "RESOLVED"
            dispute.admin_verdict = "REFUND_CLIENT"
            dispute.resolution_notes = (
                "Remboursement automatique : le vendeur n'a pas répondu dans le délai imparti (3 jours)."
            )
            dispute.resolved_at  = datetime.now(timezone.utc)

            order.order_status   = OrderStatus.DISPUTE_RESOLVED
            order.funds_released = True

            session.add(dispute)
            session.add(order)

            escalated.append({"dispute_id": dispute.id, "order_id": dispute.order_id})
            logger.info(
                f"[DisputeEscalation] Litige {dispute.id[:8]} auto-remboursé "
                f"(vendeur silencieux) — {refund_amount:.2f} HTG"
            )

        except Exception as e:
            logger.error(f"[DisputeEscalation] Erreur litige {dispute.id}: {e}")

    if escalated:
        await session.commit()

    logger.info(f"[DisputeEscalation] {len(escalated)} litige(s) auto-escaladé(s)")
    return escalated
