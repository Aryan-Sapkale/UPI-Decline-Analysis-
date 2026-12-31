-- Each row is a member in one role and one month. All *_mn columns are in
-- millions of attempts. All *_pct columns store percentages on a 0 to 100 scale.
-- The same payment can appear in both roles. Keep the partitions separate.
CREATE VIEW estimates AS
SELECT *,
       volume_mn * technical_pct / 100.0 AS technical_mn,
       volume_mn * business_pct / 100.0 AS business_mn,
       volume_mn * approved_pct / 100.0 AS approved_mn,
       -- Sensitivity to rounding to 0.01 million and 0.01 percentage points.
       MAX(0, volume_mn - 0.005) * MAX(0, technical_pct - 0.005) / 100 AS low_mn,
       (volume_mn + 0.005) * MIN(100, technical_pct + 0.005) / 100 AS high_mn
FROM member_stats;

-- ROW_NUMBER allocates exactly three places even if two members have equal rates.
-- Break rate ties by largest estimated count, then alphabetically.
CREATE VIEW ranked AS
WITH positions AS (
    SELECT *,
           ROW_NUMBER() OVER (
               PARTITION BY month, role ORDER BY technical_mn DESC, member
           ) AS count_rank,
           ROW_NUMBER() OVER (
               PARTITION BY month, role ORDER BY technical_pct DESC, technical_mn DESC, member
           ) AS rate_rank,
           SUM(technical_mn) OVER (PARTITION BY month, role) AS total_td_mn,
           SUM(technical_mn) OVER (
               PARTITION BY month, role ORDER BY technical_mn DESC, member
               ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
           ) AS running_mn
    FROM estimates
)
SELECT month, role, member, member_key, source_rank, volume_mn, approved_pct, business_pct,
       technical_pct, technical_mn, low_mn, high_mn, count_rank, rate_rank,
       100.0 * technical_mn / NULLIF(total_td_mn, 0) AS share_pct,
       100.0 * running_mn / NULLIF(total_td_mn, 0) AS cumulative_pct
FROM positions;

-- The rate for a typical attempt and the average member rate answer different questions.
CREATE VIEW role_summary AS
SELECT month, role, COUNT(*) AS members, SUM(volume_mn) AS volume_mn,
       SUM(technical_mn) AS technical_mn,
       100.0 * SUM(technical_mn) / SUM(volume_mn) AS weighted_pct,
       AVG(technical_pct) AS simple_pct,
       SUM(approved_pct * volume_mn) / SUM(volume_mn) AS approved_pct,
       SUM(business_pct * volume_mn) / SUM(volume_mn) AS business_pct,
       SUM(CASE WHEN count_rank <= 3 THEN technical_mn ELSE 0 END) AS by_count_mn,
       SUM(CASE WHEN rate_rank <= 3 THEN technical_mn ELSE 0 END) AS by_rate_mn,
       SUM(CASE WHEN count_rank <= 3 THEN share_pct ELSE 0 END) AS by_count_pct,
       SUM(CASE WHEN rate_rank <= 3 THEN share_pct ELSE 0 END) AS by_rate_pct,
       MIN(CASE WHEN cumulative_pct >= 80 THEN count_rank END) AS members_to_80,
       MIN(CASE WHEN count_rank <= 3 THEN low_mn END) >
       MAX(CASE WHEN count_rank > 3 THEN high_mn END) AS top_three_stable
FROM ranked GROUP BY month, role;

-- A matched comparison uses only members present in both lists. A missing
-- member in either top 50 is unknown, so it must never be assigned a zero rate.
CREATE VIEW matched_members AS
SELECT r.month, r.member, r.technical_pct AS remitter_pct,
       b.technical_pct AS beneficiary_pct,
       r.technical_pct - b.technical_pct AS gap_pp,
       r.count_rank AS remitter_count_rank, b.count_rank AS beneficiary_count_rank
FROM ranked AS r
JOIN ranked AS b ON r.month=b.month AND r.member_key=b.member_key
WHERE r.role='remitter' AND b.role='beneficiary';
