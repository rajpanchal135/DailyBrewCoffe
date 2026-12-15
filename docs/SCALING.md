# 1-Lakh (100,000) Row SQLite Scaling Proof

Running `python backend/scripts/benchmark_search.py` builds a temporary 100,000-row SQLite `orders` table and compares 100 lookups each by `customer_phone`, `awb`, and `order_id` before and after creating B-Tree indexes:

- **Before B-Tree indexes (`SCAN orders`):**
  - `customer_phone`: **`45.087 ms`** avg
  - `awb`: **`70.357 ms`** avg
  - `order_id` (Primary Key): **`1.118 ms`** avg
- **After B-Tree indexes (`SEARCH orders USING INDEX`):**
  - `customer_phone` (`idx_orders_customer_phone`): **`1.255 ms`** avg (**35.9× faster**)
  - `awb` (`idx_orders_awb`): **`1.182 ms`** avg (**59.5× faster**)
  - `order_id` (`sqlite_autoindex_orders_1`): **`1.053 ms`** avg

## `EXPLAIN QUERY PLAN` Output
```text
phone:    SEARCH orders USING INDEX idx_orders_customer_phone (customer_phone=?)
awb:      SEARCH orders USING INDEX idx_orders_awb (awb=?)
order_id: SEARCH orders USING INDEX sqlite_autoindex_orders_1 (order_id=?)
```

Because every lookup resolves in $O(\log N)$ through a B-Tree index with zero full-table scans, query latency remains ~`1 ms` at 1,00,000+ rows.
