
-- 1. Overall sales performance
SELECT
    COUNT(*) AS total_transactions,
    SUM(quantity) AS units_sold,
    SUM(gross_sales) AS gross_sales,
    SUM(discount) AS total_discount,
    SUM(net_sales) AS net_sales,
    AVG(net_sales) AS average_transaction_value
FROM fact_sales;


-- 2. Sales performance by region
SELECT
    region,
    COUNT(*) AS transactions,
    SUM(net_sales) AS net_sales,
    SUM(quantity) AS units_sold
FROM fact_sales
GROUP BY region
ORDER BY net_sales DESC;


-- 3. Monthly sales trend
SELECT
    DATE_TRUNC('month', order_date) AS sales_month,
    COUNT(*) AS transactions,
    SUM(gross_sales) AS gross_sales,
    SUM(discount) AS discount,
    SUM(net_sales) AS net_sales
FROM fact_sales
GROUP BY DATE_TRUNC('month', order_date)
ORDER BY sales_month;


-- 4. Top 10 products by net sales
SELECT
    product_id,
    product_name,
    category,
    SUM(quantity) AS units_sold,
    SUM(net_sales) AS net_sales
FROM fact_sales
GROUP BY
    product_id,
    product_name,
    category
ORDER BY net_sales DESC
LIMIT 10;


-- 5. Category performance
SELECT
    category,
    COUNT(*) AS transactions,
    SUM(quantity) AS units_sold,
    SUM(gross_sales) AS gross_sales,
    SUM(discount) AS total_discount,
    SUM(net_sales) AS net_sales
FROM fact_sales
GROUP BY category
ORDER BY net_sales DESC;


-- 6. Top 10 customers by net sales
SELECT
    customer_id,
    COUNT(*) AS transactions,
    SUM(net_sales) AS net_sales
FROM fact_sales
GROUP BY customer_id
ORDER BY net_sales DESC
LIMIT 10;


-- 7. Discount analysis
SELECT
    region,
    SUM(gross_sales) AS gross_sales,
    SUM(discount) AS total_discount,
    ROUND(
        100.0 * SUM(discount) / NULLIF(SUM(gross_sales), 0),
        2
    ) AS discount_percentage,
    SUM(net_sales) AS net_sales
FROM fact_sales
GROUP BY region
ORDER BY discount_percentage DESC;