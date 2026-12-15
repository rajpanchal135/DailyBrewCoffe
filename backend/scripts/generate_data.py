"""Generate deterministic synthetic orders (1,000) and tickets (60) CSVs."""

from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"

SAMPLE_ORDERS = [
    {
        "order_id": "DB10231",
        "customer_phone": "9876500011",
        "customer_name": "Asha R",
        "created_at": "2026-11-18T10:12:00",
        "status": "shipped",
        "courier": "Delhivery",
        "awb": "DL883201",
        "pincode": "560034",
        "items": "Cold Brew 6-pack x1",
        "total": 540.0,
    },
    {
        "order_id": "DB10232",
        "customer_phone": "9876500022",
        "customer_name": "Rohit K",
        "created_at": "2026-11-21T14:40:00",
        "status": "delivered",
        "courier": "BlueDart",
        "awb": "BD772110",
        "pincode": "400050",
        "items": "Beans 250g x2",
        "total": 798.0,
    },
    {
        "order_id": "DB10233",
        "customer_phone": "9876500011",
        "customer_name": "Asha R",
        "created_at": "2026-11-25T09:05:00",
        "status": "packed",
        "courier": "",
        "awb": "",
        "pincode": "560034",
        "items": "Instant Coffee x3",
        "total": 747.0,
    },
    {
        "order_id": "DB10234",
        "customer_phone": "9876500033",
        "customer_name": "Meera S",
        "created_at": "2026-11-18T18:22:00",
        "status": "returned",
        "courier": "Delhivery",
        "awb": "DL883355",
        "pincode": "110017",
        "items": "Cold Brew 6-pack x1",
        "total": 540.0,
    },
]

SAMPLE_TICKETS = [
    {
        "ticket_id": "T501",
        "customer_phone": "9876500011",
        "created_at": "2026-11-26T11:00:00",
        "channel": "whatsapp",
        "message": "where is my order??",
        "status": "open",
    },
    {
        "ticket_id": "T502",
        "customer_phone": "9876500033",
        "created_at": "2026-11-26T12:30:00",
        "channel": "email",
        "message": "I never got my coffee, refund please",
        "status": "open",
    },
]

_FIRST_NAMES = [
    "Aarav", "Ananya", "Vikram", "Priya", "Karan", "Neha", "Siddharth",
    "Divya", "Arjun", "Kavya", "Rohan", "Sneha", "Aditya", "Pooja",
]
_LAST_INITIALS = ["S", "M", "K", "R", "P", "N", "T", "V", "G", "B"]
_PINCODES = ["560034", "400050", "110017", "600001", "500081", "411001", "700001", "380015"]
_CATALOG = [
    ("Cold Brew 6-pack", 540.0),
    ("Beans 250g", 399.0),
    ("Instant Coffee", 249.0),
]
_COURIERS = [("Delhivery", "DL"), ("BlueDart", "BD"), ("DTDC", "DT"), ("EcomExpress", "EE")]
_CHANNELS = ["whatsapp", "email", "chat"]
_TICKET_MESSAGES = [
    "Where is my order? It has been days.",
    "Can you share the tracking link for my shipment?",
    "Order still shows packed, when will it ship?",
    "Courier says delivered but I have not received it.",
    "My package is delayed beyond 7 days, please escalate.",
    "Need update on my coffee order.",
]


def generate_orders(total_orders: int = 1000, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    orders = [dict(row) for row in SAMPLE_ORDERS]

    customers = [
        (
            f"98{rng.randint(10000000, 99999999)}",
            f"{rng.choice(_FIRST_NAMES)} {rng.choice(_LAST_INITIALS)}",
            rng.choice(_PINCODES),
        )
        for _ in range(420)
    ]
    today = datetime(2026, 11, 27, 18, 0, 0)
    awb_counter = 100000
    next_id = 10235

    # Guarantee 50 delayed shipped orders (>7 days before 2026-11-27)
    for _ in range(50):
        phone, name, pincode = rng.choice(customers)
        days_ago = rng.randint(8, 22)
        dt = today - timedelta(
            days=days_ago,
            hours=rng.randint(0, 17),
            minutes=rng.randint(0, 59),
            seconds=rng.randint(0, 59),
        )
        courier, prefix = rng.choice(_COURIERS)
        awb_counter += 1
        item_name, unit_price = rng.choice(_CATALOG)
        qty = rng.randint(1, 3)
        orders.append({
            "order_id": f"DB{next_id}",
            "customer_phone": phone,
            "customer_name": name,
            "created_at": dt.strftime("%Y-%m-%dT%H:%M:%S"),
            "status": "shipped",
            "courier": courier,
            "awb": f"{prefix}{awb_counter}",
            "pincode": pincode,
            "items": f"{item_name} x{qty}",
            "total": round(unit_price * qty, 2),
        })
        next_id += 1

    statuses = ["delivered", "delivered", "delivered", "shipped", "packed", "returned"]
    while len(orders) < total_orders:
        phone, name, pincode = rng.choice(customers)
        days_ago = rng.randint(0, 26)
        dt = today - timedelta(
            days=days_ago,
            hours=rng.randint(0, 17),
            minutes=rng.randint(0, 59),
            seconds=rng.randint(0, 59),
        )
        status = rng.choice(statuses)
        if status == "packed":
            courier, awb = "", ""
        else:
            courier, prefix = rng.choice(_COURIERS)
            awb_counter += 1
            awb = f"{prefix}{awb_counter}"

        item_name, unit_price = rng.choice(_CATALOG)
        qty = rng.randint(1, 3)
        orders.append({
            "order_id": f"DB{next_id}",
            "customer_phone": phone,
            "customer_name": name,
            "created_at": dt.strftime("%Y-%m-%dT%H:%M:%S"),
            "status": status,
            "courier": courier,
            "awb": awb,
            "pincode": pincode,
            "items": f"{item_name} x{qty}",
            "total": round(unit_price * qty, 2),
        })
        next_id += 1

    return orders


def generate_tickets(orders: list[dict], total_tickets: int = 60, seed: int = 42) -> list[dict]:
    rng = random.Random(seed + 1)
    tickets = [dict(row) for row in SAMPLE_TICKETS]
    today = datetime(2026, 11, 27, 17, 0, 0)

    # Give Asha R (9876500011) a second open ticket -> multi-ticket customer
    tickets.append({
        "ticket_id": "T503",
        "customer_phone": "9876500011",
        "created_at": "2026-11-26T16:10:00",
        "channel": "email",
        "message": "Still waiting for my tracking number on DB10233",
        "status": "open",
    })

    # Pick phones from delayed shipped orders and general orders
    delayed_phones = list({o["customer_phone"] for o in orders[4:54]})
    all_phones = list({o["customer_phone"] for o in orders})

    next_tid = 504
    # Create a few guaranteed multi-open-ticket customers
    for phone in delayed_phones[:5]:
        for offset in (1, 2):
            if len(tickets) >= total_tickets:
                break
            dt = today - timedelta(days=offset, hours=rng.randint(1, 10))
            tickets.append({
                "ticket_id": f"T{next_tid}",
                "customer_phone": phone,
                "created_at": dt.strftime("%Y-%m-%dT%H:%M:%S"),
                "channel": rng.choice(_CHANNELS),
                "message": rng.choice(_TICKET_MESSAGES),
                "status": "open",
            })
            next_tid += 1

    # Add one no-order customer ticket
    if len(tickets) < total_tickets:
        tickets.append({
            "ticket_id": f"T{next_tid}",
            "customer_phone": "9876500099",
            "created_at": "2026-11-26T15:00:00",
            "channel": "whatsapp",
            "message": "Placed order yesterday, no confirmation yet.",
            "status": "open",
        })
        next_tid += 1

    while len(tickets) < total_tickets:
        phone = rng.choice(all_phones)
        dt = today - timedelta(days=rng.randint(0, 10), hours=rng.randint(0, 12))
        status = "open" if rng.random() < 0.7 else "closed"
        tickets.append({
            "ticket_id": f"T{next_tid}",
            "customer_phone": phone,
            "created_at": dt.strftime("%Y-%m-%dT%H:%M:%S"),
            "channel": rng.choice(_CHANNELS),
            "message": rng.choice(_TICKET_MESSAGES),
            "status": status,
        })
        next_tid += 1

    return tickets


def write_csvs(data_dir: str | Path = DATA_DIR) -> tuple[Path, Path]:
    out_dir = Path(data_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    orders = generate_orders()
    tickets = generate_tickets(orders)

    orders_path = out_dir / "orders.csv"
    order_fields = [
        "order_id", "customer_phone", "customer_name", "created_at",
        "status", "courier", "awb", "pincode", "items", "total",
    ]
    with orders_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=order_fields)
        writer.writeheader()
        writer.writerows(orders)

    tickets_path = out_dir / "tickets.csv"
    ticket_fields = ["ticket_id", "customer_phone", "created_at", "channel", "message", "status"]
    with tickets_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=ticket_fields)
        writer.writeheader()
        writer.writerows(tickets)

    return orders_path, tickets_path


if __name__ == "__main__":
    o_path, t_path = write_csvs()
    print(f"Generated {o_path} and {t_path}")
