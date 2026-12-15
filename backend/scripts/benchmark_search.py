"""Benchmark 100,000-row SQLite lookups before vs. after B-Tree indexes."""

from __future__ import annotations

import sqlite3
import tempfile
import time
from pathlib import Path


def run_benchmark(n_orders: int = 100_000, iterations: int = 100) -> dict:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_file = Path(tmpdir) / "bench_100k.db"
        conn = sqlite3.connect(str(db_file))
        conn.row_factory = sqlite3.Row
        conn.execute(
            """
            CREATE TABLE orders (
                order_id TEXT PRIMARY KEY COLLATE NOCASE,
                customer_phone TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL,
                courier TEXT,
                awb TEXT COLLATE NOCASE,
                pincode TEXT NOT NULL,
                items TEXT NOT NULL,
                total REAL NOT NULL
            )
            """
        )

        statuses = ("delivered", "shipped", "packed", "returned")
        rows = [
            (
                f"DB{100000 + i}",
                f"98{10000000 + (i % 40_000):08d}",
                f"Customer {i % 40_000}",
                f"2026-11-{1 + (i % 27):02d}T10:00:00",
                statuses[i % 4],
                None if statuses[i % 4] == "packed" else "Delhivery",
                None if statuses[i % 4] == "packed" else f"DL{1000000 + i}",
                "560034",
                "Cold Brew 6-pack x1",
                540.0,
            )
            for i in range(n_orders)
        ]
        conn.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            rows,
        )
        conn.commit()

        sample_phones = [f"98{10000000 + (i * 397) % 40_000:08d}" for i in range(iterations)]
        sample_awbs = [f"DL{1000000 + ((i * 997) % 100_000 // 4) * 4 + 1}" for i in range(iterations)]
        sample_orders = [f"DB{100000 + (i * 997) % 100_000}" for i in range(iterations)]

        def _time_sql(sql: str, params: list[str]) -> float:
            t0 = time.perf_counter()
            for p in params:
                conn.execute(sql, (p,)).fetchall()
            return round(((time.perf_counter() - t0) * 1000.0) / len(params), 3)

        before = {
            "phone_ms": _time_sql("SELECT * FROM orders WHERE customer_phone = ?", sample_phones),
            "awb_ms": _time_sql("SELECT * FROM orders WHERE awb = ?", sample_awbs),
            "order_id_ms": _time_sql("SELECT * FROM orders WHERE order_id = ?", sample_orders),
        }

        conn.execute("CREATE INDEX idx_orders_customer_phone ON orders(customer_phone)")
        conn.execute("CREATE INDEX idx_orders_awb ON orders(awb)")
        conn.commit()

        after = {
            "phone_ms": _time_sql("SELECT * FROM orders WHERE customer_phone = ?", sample_phones),
            "awb_ms": _time_sql("SELECT * FROM orders WHERE awb = ?", sample_awbs),
            "order_id_ms": _time_sql("SELECT * FROM orders WHERE order_id = ?", sample_orders),
        }

        plans = {
            "phone": " | ".join(
                r["detail"]
                for r in conn.execute(
                    "EXPLAIN QUERY PLAN SELECT * FROM orders WHERE customer_phone = ?",
                    (sample_phones[0],),
                ).fetchall()
            ),
            "awb": " | ".join(
                r["detail"]
                for r in conn.execute(
                    "EXPLAIN QUERY PLAN SELECT * FROM orders WHERE awb = ?",
                    (sample_awbs[0],),
                ).fetchall()
            ),
            "order_id": " | ".join(
                r["detail"]
                for r in conn.execute(
                    "EXPLAIN QUERY PLAN SELECT * FROM orders WHERE order_id = ?",
                    (sample_orders[0],),
                ).fetchall()
            ),
        }
        conn.close()
        return {"before": before, "after": after, "plans": plans}


if __name__ == "__main__":
    res = run_benchmark()
    print("100,000-row SQLite Benchmark (avg ms over 100 queries):")
    print(f"  Before B-Tree indexes: phone={res['before']['phone_ms']} ms | awb={res['before']['awb_ms']} ms | order_id(PK)={res['before']['order_id_ms']} ms")
    print(f"  After  B-Tree indexes: phone={res['after']['phone_ms']} ms | awb={res['after']['awb_ms']} ms | order_id(PK)={res['after']['order_id_ms']} ms")
    print("EXPLAIN QUERY PLAN (after indexes):")
    for k, v in res["plans"].items():
        print(f"  {k}: {v}")
