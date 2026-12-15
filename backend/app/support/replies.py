"""Status-aware suggested replies for support agents and automated lookups."""

from __future__ import annotations


def build_suggested_reply(latest_order: dict | None, is_delayed: bool = False) -> str:
    """Generate a deterministic, polite reply from an order's status."""
    if latest_order is None:
        return (
            "Hi! Thanks for reaching out to Daily Brew. We couldn't find an order linked to this "
            "phone number yet. Please share your Order ID (e.g., DB10231) so we can check right away."
        )

    name = latest_order.get("customer_name") or "there"
    oid = latest_order["order_id"]
    items = latest_order["items"]
    status = str(latest_order.get("status", "")).lower()
    courier = latest_order.get("courier")
    awb = latest_order.get("awb")

    tracking_parts: list[str] = []
    if courier:
        tracking_parts.append(f"via {courier}")
    if awb:
        tracking_parts.append(f"(AWB: {awb})")
    tracking = (" " + " ".join(tracking_parts)) if tracking_parts else ""

    if status == "packed":
        return (
            f"Hi {name}, your order {oid} ({items}) is packed and ready for dispatch. "
            "Orders ship in 1–2 business days, and we'll share tracking details once picked up."
        )
    if status == "shipped":
        if is_delayed:
            return (
                f"Hi {name}, we're sorry for the delay on your order {oid} ({items}), shipped{tracking}. "
                "Since it has been in transit over 7 days, we are escalating this with our courier partner for a priority update."
            )
        return (
            f"Hi {name}, your order {oid} ({items}) has shipped{tracking}. "
            "Delivery typically takes 3–7 business days depending on your pin code."
        )
    if status == "delivered":
        return (
            f"Hi {name}, your order {oid} ({items}) shows as delivered{tracking}. "
            "Please check with your building reception or family members, and reply here if you still need assistance."
        )
    if status == "returned":
        return (
            f"Hi {name}, we're sorry about your order {oid} ({items}). "
            f"Our records show this shipment was returned{tracking}. "
            "Our support team is reviewing this right away and will assist you with the next steps."
        )
    return f"Hi {name}, our support team is checking your order {oid} ({items}) and will update you shortly."
