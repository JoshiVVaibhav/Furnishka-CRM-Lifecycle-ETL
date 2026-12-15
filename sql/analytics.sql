-- All metrics use the loaded, validated snapshot and the assignment as-of date.

-- query: lifecycle_stage_counts
-- Counts current valid leads once, by their single routed lifecycle stage.
SELECT lifecycle_stage, COUNT(*) AS lead_count
FROM leads
GROUP BY lifecycle_stage
ORDER BY lifecycle_stage;

-- query: team_priority_workload
-- Counts current valid leads once for each assigned team and priority.
SELECT team, priority, COUNT(*) AS lead_count
FROM leads
GROUP BY team, priority
ORDER BY team, CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END;

-- query: customer_ltv_renewal_window
-- The renewal window is 2026-11-16 through 2027-02-14 inclusive (90 days).
-- Customer LTV is the sum of all loaded order amounts for customers with at least
-- one contract ending in that window; it is historical order revenue, not forecast ARR.
WITH renewal_customers AS (
    SELECT DISTINCT lead_id
    FROM orders
    WHERE contract_end_date BETWEEN '2026-11-16' AND '2027-02-14'
),
customer_value AS (
    SELECT lead_id, SUM(amount) AS lifetime_value
    FROM orders
    GROUP BY lead_id
)
SELECT COUNT(*) AS customers_in_renewal_window,
       SUM(customer_value.lifetime_value) AS total_lifetime_value
FROM customer_value
JOIN renewal_customers USING (lead_id);

-- query: source_sql_conversion_share
-- SQL-or-better means SQL, Opportunity, or a customer lifecycle stage.
-- Share is qualifying leads divided by all valid leads from that source.
SELECT source,
       COUNT(*) AS valid_leads,
       SUM(CASE WHEN lifecycle_stage IN (
           'SQL', 'Opportunity', 'Onboarding', 'Active Customer',
           'Renewal', 'Lapsed Customer', 'Service'
       ) THEN 1 ELSE 0 END)
           AS sql_or_better_leads,
       ROUND(
           1.0 * SUM(CASE WHEN lifecycle_stage IN (
               'SQL', 'Opportunity', 'Onboarding', 'Active Customer',
               'Renewal', 'Lapsed Customer', 'Service'
           ) THEN 1 ELSE 0 END)
           / NULLIF(COUNT(*), 0),
           4
       ) AS conversion_share
FROM leads
GROUP BY source
ORDER BY conversion_share DESC, valid_leads DESC, source;

-- query: high_severity_open_customers
-- Open includes Open, Pending and Escalated tickets. Customer value is all order
-- revenue in the snapshot; customers with multiple matching tickets appear once.
WITH customer_values AS (
    SELECT lead_id, SUM(amount) AS lifetime_value
    FROM orders
    GROUP BY lead_id
),
active_high_tickets AS (
    SELECT DISTINCT lead_id
    FROM tickets
    WHERE severity = 'High'
      AND status IN ('Open', 'Pending', 'Escalated')
)
SELECT l.lead_id, l.company, customer_values.lifetime_value
FROM leads AS l
JOIN customer_values USING (lead_id)
JOIN active_high_tickets USING (lead_id)
ORDER BY customer_values.lifetime_value DESC, l.lead_id;
