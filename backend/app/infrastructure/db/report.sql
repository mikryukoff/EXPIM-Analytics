-- :start включительно, :end исключительно. Обе границы в UTC.
-- Каждая ветвь даёт отдельный вклад. Расходы не размножаются по партиям.
-- В MVP таблицы возвратов пусты. Ветви возвратов оставлены для расширения.
WITH movements(sale_id, revenue, cost, expense) AS (
    SELECT id, qty * unit_price_kop, 0, 0
    FROM sales WHERE sold_at >= :start AND sold_at < :end
    UNION ALL
    SELECT s.id, 0, a.qty * r.unit_cost_kop, 0
    FROM sales s JOIN sale_allocations a ON a.sale_id = s.id
    JOIN receipts r ON r.id = a.receipt_id
    WHERE s.sold_at >= :start AND s.sold_at < :end
    UNION ALL
    SELECT sale_id, 0, 0, amount_kop FROM expenses
    WHERE occurred_at >= :start AND occurred_at < :end
    UNION ALL
    SELECT sale_id, -refund_kop, 0, 0 FROM sale_returns
    WHERE returned_at >= :start AND returned_at < :end
    UNION ALL
    SELECT t.sale_id, 0, -a.qty * r.unit_cost_kop, 0
    FROM sale_returns t JOIN return_allocations a ON a.return_id = t.id
    JOIN receipts r ON r.id = a.receipt_id
    WHERE t.returned_at >= :start AND t.returned_at < :end
)
SELECT l.product_id, l.marketplace,
       SUM(m.revenue) AS revenue_kop, SUM(m.cost) AS cogs_kop,
       SUM(m.expense) AS expenses_kop,
       SUM(m.revenue - m.cost - m.expense) AS profit_kop
FROM movements m JOIN sales s ON s.id = m.sale_id
JOIN listings l ON l.id = s.listing_id
GROUP BY l.product_id, l.marketplace
ORDER BY l.product_id, l.marketplace;
