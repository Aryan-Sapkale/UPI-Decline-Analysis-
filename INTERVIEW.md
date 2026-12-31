# Demonstrating the project

## A one-minute walkthrough

Start on **Remitters** and explain the decision. “An operations team has time to review three members. If the aim is to cover the most technically declined attempts, should it choose the highest rates or the largest counts?”

1. Select **Rate**. Baroda U.P. Bank has the highest rate at 7.63%. It handled 53.78 million attempts.
2. Select **Count**. State Bank of India ranks second in estimated declines despite ranking 29th in rate. It handled 5.37 billion attempts. Point to the multiplication in the README.
3. Compare the two shortlists. Ranking by count covers about 51.35% of estimated remitter technical declines, compared with 27.88% by rate. The count-based list covers about 1.84 times as many affected attempts.
4. Explain a limit. “These are monthly aggregates. Before blaming a bank or proposing a fix, I’d ask for error codes and incident logs and compare several months.”

## Questions worth practising

**Why use a weighted average?** A small member and a large member have equal influence in a simple average. Weighting by volume gives every reported attempt equal influence. For remitters, the resulting rate is 0.543%, compared with a simple mean of 1.135%.

**Why use SQL window functions?** Each member needs its own row, its rank and the total for its role. A window function keeps the detail while calculating those values. A grouped query is useful for the two summary rows.

**Why do the two source tables have 100 rows but the join has 46?** Each list has 50 members, with 46 in common. An inner join keeps only the common labels. Different roles can refer to the same underlying attempt, so summing both lists would be misleading.

**Did the project reduce declines?** There is no measured change. At the illustrative 20% setting, the model gives 11.59 million fewer remitter technical declines for the count-based shortlist versus 6.29 million for the rate-based shortlist. The assumptions are equal relative improvements and fixed traffic.

## Make the analysis your own

Suppose the team can review a fourth remitter. Run the query below in the included SQLite database, or append it to `sql/questions.sql` and rerun `analyze.py --queries`. Explain how much additional coverage the fourth member provides. Then switch to the beneficiary side and write a sentence comparing the two outcomes.

```sql
SELECT member, count_rank,
       ROUND(technical_mn, 2) AS estimated_declines_mn,
       ROUND(share_pct, 2) AS added_share_pct,
       ROUND(cumulative_pct, 2) AS coverage_pct
FROM ranked
WHERE role = 'remitter' AND count_rank BETWEEN 3 AND 4
ORDER BY count_rank;
```

Check your result against the report. India Post Payments Bank Limited adds roughly 6.27 million estimated technical declines and raises the cumulative share to approximately 56.91%. Rounding each individual percentage before summing can produce a slightly different result.

## Résumé wording

Use the parts you have reproduced and can explain. Put the work under **Projects**.

**UPI Payment Reliability Analysis | Python, pandas, SQL (SQLite), JavaScript**

- Cleaned and validated 100 NPCI member records across two payment roles and used SQL window functions to rank technical declines by rate and estimated count.
- Compared two ways to prioritise investigations in an interactive dashboard. The top three remitters by count accounted for 51.35% of estimated technical declines among the 50 listed remitters, versus 27.88% for the top three by rate.
