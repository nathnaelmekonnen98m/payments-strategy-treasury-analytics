-- Grain: one payment attempt. Dollar values stored in cents until aggregation.
CREATE VIEW daily AS
SELECT day, count(*) attempts, sum(ok) captured,
       sum(gross)/100.0 tpv, sum(fee)/100.0 revenue,
       sum(cost)/100.0 cost, sum(refund)/100.0 refunds,
       sum(dispute)/100.0 disputes, sum(loss)/100.0 losses,
       sum(gross-fee-refund-dispute+loss)/100.0 merchant_due
FROM payments GROUP BY day;

CREATE VIEW monthly AS
WITH activity AS (
 SELECT DISTINCT substr(day,1,7) m, merchant FROM payments WHERE ok=1
), cohort AS (
 SELECT a.m, count(*) active, count(b.m) retained
 FROM activity a LEFT JOIN activity b ON a.m=strftime('%Y-%m',b.m||'-01','+1 month')
 AND a.merchant=b.merchant GROUP BY a.m
), totals AS (
 SELECT substr(day,1,7) m, sum(tpv) volume, sum(revenue) fees,
 sum(revenue-cost-losses) profit, sum(captured)*1.0/sum(attempts) success
 FROM daily GROUP BY 1
)
SELECT m,volume,fees,profit,fees/volume take_rate,profit/fees margin,success,
 active,retained*1.0/lag(active) over(order by m) retention
FROM totals JOIN cohort USING(m) ORDER BY m;
