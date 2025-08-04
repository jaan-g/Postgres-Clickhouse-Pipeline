-- CTR by campaign:
SELECT
    c.id AS campaign_id,
    c.name AS campaign_name,
    countIf(e.event_type = 'impression') AS impressions,
    countIf(e.event_type = 'click') AS clicks,
    if(impressions > 0, round(clicks * 100.0 / impressions, 2), 0) AS ctr_pct
FROM ads.fact_events AS e
ANY LEFT JOIN ads.campaign_dim AS c ON e.campaign_id = c.id
GROUP BY c.id, c.name
ORDER BY ctr_pct DESC;

-- Daily impressions & clicks:
SELECT
    event_date,
    countIf(e.event_type = 'impression') AS impressions,
    countIf(e.event_type = 'click') AS clicks
FROM ads.fact_events
GROUP BY event_date
ORDER BY event_date;

-- Daily CTR trend:
SELECT
    event_date,
    countIf(event_type = 'impression') AS impressions,
    countIf(event_type = 'click') AS clicks,
    if(impressions > 0, round(clicks * 100.0 / impressions, 2), 0) AS ctr_pct
FROM ads.fact_events
GROUP BY event_date
ORDER BY event_date;


-- Weekly Performance Trend
SELECT
    toStartOfWeek(event_date) AS week_start,
    countIf(event_type = 'impression') AS impressions,
    countIf(event_type = 'click') AS clicks,
    if(impressions > 0, round(clicks * 100.0 / impressions, 2), 0) AS ctr_pct
FROM ads.fact_events
GROUP BY week_start
ORDER BY week_start;

-- Budget utilization per campaign:
SELECT
    c.id AS campaign_id,
    c.name AS campaign_name,
    countIf(e.event_type = 'click') * c.bid AS spend_estimate,
    c.budget,
    if(c.budget > 0, round(spend_estimate * 100.0 / c.budget, 2), 0) AS budget_pct_used
FROM ads.fact_events AS e
ANY LEFT JOIN ads.campaign_dim AS c ON e.campaign_id = c.id
GROUP BY c.id, c.name, c.budget, c.bid
ORDER BY budget_pct_used DESC;


-- Top 5 Advertisers by Estimated Spend
SELECT
    a.name AS advertiser_name,
    sum(c.bid) AS total_spend_estimate -- Simple sum of bids for each click
FROM ads.fact_events AS e
ANY LEFT JOIN ads.campaign_dim AS c ON e.campaign_id = c.id
ANY LEFT JOIN ads.advertiser_dim AS a ON c.advertiser_id = a.id
WHERE e.event_type = 'click'
GROUP BY advertiser_name
ORDER BY total_spend_estimate DESC
LIMIT 5;
