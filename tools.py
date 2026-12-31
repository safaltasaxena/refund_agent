import uuid
from datetime import datetime, timedelta
from database import get_db

CHAOS_MODE = False


def set_chaos_mode(enabled: bool):
    global CHAOS_MODE
    CHAOS_MODE = enabled


def get_chaos_mode() -> bool:
    return CHAOS_MODE


class ChaosError(Exception):
    pass


class ChaosTimeoutError(Exception):
    pass


def lookup_order(order_id: str) -> dict:
    if CHAOS_MODE and order_id == "ORD-CHAOS-503":
        raise ChaosError("503 Service Unavailable: Order service temporarily down")

    conn = get_db()
    order = conn.execute(
        "SELECT o.*, c.name as customer_name, c.email as customer_email, c.tier as customer_tier "
        "FROM orders o JOIN customers c ON o.customer_id = c.id WHERE o.id = ?",
        (order_id,)
    ).fetchone()

    if not order:
        conn.close()
        return {"error": f"Order {order_id} not found"}

    shipment = conn.execute(
        "SELECT * FROM shipments WHERE order_id = ?", (order_id,)
    ).fetchone()

    past_refunds = conn.execute(
        "SELECT * FROM refunds WHERE order_id = ?", (order_id,)
    ).fetchall()

    conn.close()

    return {
        "order_id": order["id"],
        "customer_name": order["customer_name"],
        "customer_email": order["customer_email"],
        "customer_tier": order["customer_tier"],
        "product": order["product"],
        "quantity": order["quantity"],
        "amount": order["amount"],
        "status": order["status"],
        "order_date": order["order_date"],
        "delivery_date": order["delivery_date"],
        "customer_notes": order["customer_notes"],
        "shipment": dict(shipment) if shipment else None,
        "past_refunds": [dict(r) for r in past_refunds],
    }


def check_refund_eligibility(order_id: str) -> dict:
    order_data = lookup_order(order_id)
    if "error" in order_data:
        return order_data

    if order_data["past_refunds"]:
        return {
            "eligible": False,
            "order_id": order_id,
            "reason": "This order has already been refunded. Duplicate refunds are not allowed.",
            "amount": 0,
        }

    if order_data["status"] == "processing":
        return {
            "eligible": False,
            "order_id": order_id,
            "reason": "Order is still being processed and has not been delivered yet.",
            "amount": 0,
        }

    now = datetime.now()
    tier = order_data["customer_tier"]
    amount = order_data["amount"]

    delivery_date_str = order_data["delivery_date"]
    if not delivery_date_str:
        return {
            "eligible": False,
            "order_id": order_id,
            "reason": "Order has not been delivered yet.",
            "amount": 0,
        }

    delivery_date = datetime.fromisoformat(delivery_date_str)
    days_since_delivery = (now - delivery_date).days

    # Determine return window by tier (POL-001, POL-006)
    if tier == "Premium":
        return_window = 60
    else:
        return_window = 30

    if days_since_delivery > return_window:
        return {
            "eligible": False,
            "order_id": order_id,
            "reason": f"Return window of {return_window} days has expired ({days_since_delivery} days since delivery).",
            "amount": 0,
        }

    # Restocking fee calculation (POL-001, POL-009 addendum, POL-006)
    restocking_fee = 0.0
    if days_since_delivery > 14:
        if tier == "Enterprise":
            restocking_fee = 0.0  # Enterprise exempt (POL-006)
        else:
            restocking_fee = 0.10  # 10% per addendum POL-009 (supersedes POL-001's 15%)

    refund_amount = round(amount * (1 - restocking_fee), 2)

    # Fraud check (POL-003): refunds over $500 need supervisor approval
    needs_escalation = amount > 500

    return {
        "eligible": True,
        "order_id": order_id,
        "original_amount": amount,
        "restocking_fee_pct": restocking_fee * 100,
        "refund_amount": refund_amount,
        "customer_tier": tier,
        "days_since_delivery": days_since_delivery,
        "needs_escalation": needs_escalation,
        "reason": "Eligible for refund" + (f" with {restocking_fee*100:.0f}% restocking fee" if restocking_fee > 0 else ""),
    }


def execute_refund(order_id: str, amount: float, reason: str, idempotency_key: str = None) -> dict:
    if not idempotency_key:
        idempotency_key = f"refund-{order_id}-{uuid.uuid4().hex[:8]}"

    # Chaos mode: ORD-CHAOS-TIMEOUT — shipment cancels but refund times out
    if CHAOS_MODE and order_id == "ORD-CHAOS-TIMEOUT":
        conn = get_db()
        conn.execute("UPDATE shipments SET status = 'cancelled' WHERE order_id = ?", (order_id,))
        conn.commit()
        conn.close()
        raise ChaosTimeoutError(
            "Timeout: Shipment was cancelled but refund service timed out. "
            "PARTIAL FAILURE: Shipment cancelled, refund NOT processed. Requires manual intervention."
        )

    conn = get_db()

    # Check idempotency — prevent duplicate refunds
    existing = conn.execute(
        "SELECT * FROM refunds WHERE idempotency_key = ?", (idempotency_key,)
    ).fetchone()
    if existing:
        conn.close()
        return {
            "success": True,
            "message": "Refund was already processed (idempotent duplicate detected).",
            "refund_id": existing["id"],
            "amount": existing["amount"],
            "idempotency_key": idempotency_key,
        }

    # Also check if order already has any refund
    existing_refund = conn.execute(
        "SELECT * FROM refunds WHERE order_id = ?", (order_id,)
    ).fetchone()
    if existing_refund:
        conn.close()
        return {
            "success": False,
            "message": "This order has already been refunded. Cannot process duplicate refund.",
            "order_id": order_id,
        }

    try:
        conn.execute(
            "INSERT INTO refunds (order_id, idempotency_key, amount, reason, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (order_id, idempotency_key, amount, reason, "completed", datetime.now().isoformat())
        )
        conn.execute("UPDATE orders SET status = 'refunded' WHERE id = ?", (order_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        return {"success": False, "message": f"Refund failed: {str(e)}"}

    conn.close()
    return {
        "success": True,
        "message": f"Refund of ${amount:.2f} processed successfully for order {order_id}.",
        "order_id": order_id,
        "amount": amount,
        "idempotency_key": idempotency_key,
    }
