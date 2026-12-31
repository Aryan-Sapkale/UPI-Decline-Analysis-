-- Open outputs/upi.sqlite in SQLite or use the command in the README.
-- 1. What fraction of attempts did each role report as technical declines?
SELECT role, members, ROUND(volume_mn / 1000, 3) AS attempts_bn,
       ROUND(technical_mn, 2) AS est_technical_mn,
       ROUND(weighted_pct, 3) AS weighted_pct, ROUND(simple_pct, 3) AS simple_pct,
       members_to_80
FROM role_summary;

-- 2. Does a three-member review cover more estimated declines if we rank
-- members by count or by rate? The groups overlap, so do not add their shares.
SELECT role, ROUND(by_count_pct, 2) AS by_count_pct,
       ROUND(by_rate_pct, 2) AS by_rate_pct,
       ROUND(by_count_mn / NULLIF(by_rate_mn, 0), 2) AS coverage_multiple,
       top_three_stable
FROM role_summary;

-- 3. Which members appear on either list? Compare the two ranks.
SELECT role, member, count_rank, rate_rank, technical_pct,
       ROUND(technical_mn, 3) AS est_technical_mn, ROUND(share_pct, 2) AS share_pct
FROM ranked
WHERE count_rank <= 3 OR rate_rank <= 3
ORDER BY role DESC, count_rank;

-- 4. Which members have the largest absolute rate gaps across roles?
SELECT member, remitter_pct, beneficiary_pct, ROUND(gap_pp, 2) AS gap_pp
FROM matched_members ORDER BY ABS(gap_pp) DESC LIMIT 5;
