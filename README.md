# UPI payment reliability analysis

**If a payments team can investigate only three UPI members, which three should it choose?** This project compares two ways to prioritise incidents using the National Payments Corporation of India (NPCI) member tables for August 2025.

**Start with the report.** Open [outputs/UPI-Report.html](outputs/UPI-Report.html) in Chrome, Edge or Firefox after extracting the ZIP. It runs offline. Switch between the sending and receiving sides, then compare the **Count** and **Rate** buttons. The table supports sorting, search and CSV export. The slider models a hypothetical relative reduction in technical declines.

## Recommendation

To investigate the largest number of affected attempts, start with **Bank of India, State Bank of India and Union Bank of India** on the sending side. These three account for approximately 57.94 million of the 112.82 million estimated technical declines in the top 50 remitters. Ask for hourly attempt counts, error codes and incident logs to test whether particular periods explain the totals.

Keep a separate watchlist for unusually high rates. Baroda U.P. Bank had the highest remitter rate at 7.63%, while State Bank of India had a rate of only 0.42%. Their volumes differ enough that the estimated counts are 4.10 million and 22.55 million respectively. A high rate is useful for identifying concentrated problems, even when the absolute count is smaller.

| August 2025 metric | Remitters, sending side | Beneficiaries, receiving side |
|---|---:|---:|
| Members in published list | 50 | 50 |
| Reported volume in millions | 20,779.42 | 19,801.02 |
| Estimated technical declines in millions | 112.82 | 48.41 |
| Volume-weighted technical decline rate | 0.543% | 0.244% |
| Average member technical decline rate | 1.135% | 1.088% |
| Share of estimated technical declines in top three by count | 51.35% | 41.69% |
| Share in top three by rate | 27.88% | 28.88% |
| Members needed to reach 80% of estimated technical declines | 13 | 14 |

The two roles can describe the same payment. Adding their volumes would double count attempts. The two ways of selecting three members also overlap. For example, Bank of India appears on both remitter shortlists.

## Reproduce the analysis

The project includes the input, completed database and rendered results. Rebuilding requires Python 3.10 or newer with SQLite window function support and pandas. It was tested with Python 3.12, pandas 2.2.3 and SQLite 3.55.0. Run these commands from the extracted project folder.

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe analyze.py --queries
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**macOS or Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python analyze.py --queries
.venv/bin/python -m unittest discover -s tests -v
```

The script replaces the five generated files in `outputs/`. Only dependency installation needs internet access. Omit `--queries` to skip printing the four example queries. To write your own SQL, open `outputs/upi.sqlite` with a SQLite client. The generated CSV files can also be imported into Excel or Power BI.

An optional JavaScript test runs with Node.js 18 or newer. From the project root, use `node tests/report.cjs` to check report calculations, search, pagination and CSV content without opening a browser.

## How the analysis works

1. **Prepare the data.** [analyze.py](analyze.py) reads the [frozen source extract](data/npci_2025_08.json). Each row represents one member, one role and one month. pandas removes thousands separators, parses percentages, standardises whitespace and checks for duplicate member names within a role. The source rank must run from 1 through 50 in each list.
2. **Validate each row.** Approved, business decline and technical decline rates must each fall between 0% and 100%. These rates are rounded individually, so their sum can differ from 100% by up to 0.015 percentage points. The pipeline keeps the reported precision and rejects missing rates.
3. **Estimate and rank.** [SQL views](sql/analysis.sql) multiply volume by the technical decline rate, using the same units as the source. A common table expression and window functions rank members within each role, calculate their contribution and accumulate the share as members are added. A tie in rates is broken by estimated count, then name.
4. **Compare the lists.** A SQL inner join matches the 46 names that occur in both lists. The 100 aggregate rows represent 54 distinct member labels. A member missing from one top 50 has an unknown rate in that role.
5. **Check rounding.** Under conventional nearest rounding, vary each displayed volume by ±0.005 million and technical rate by ±0.005 percentage points. In each role, the smallest lower bound among the first three by count still exceeds every other member’s upper bound. This checks shortlist membership only.
6. **Report results.** The script embeds SQL outputs into a [standalone HTML template](report/template.html). All aggregate figures come from the same views as the CSV exports. Search affects the table and the download, while the indicators continue to show all 50 entries for that role.

### Example calculation

State Bank of India reported 5,368.74 million remitter attempts and a 0.42% technical decline rate. Multiplication gives 5,368.74 × 0.42 ÷ 100 = **22.548708 million** estimated declines. It ranks second by estimated count and 29th by rate.

The overall rate divides the sum of estimated technical declines by total attempts. A simple average gives each member equal weight regardless of traffic. The weighted rate is the relevant measure for an attempt drawn from these 50 members.

### File guide

| File | Purpose |
|---|---|
| [sql/questions.sql](sql/questions.sql) | Four queries covering weighted rates, shortlist comparison, rankings and cross-role differences |
| [outputs/ranked.csv](outputs/ranked.csv) | One row per member and role, with rankings, rounding bounds and cumulative shares |
| [outputs/role_summary.csv](outputs/role_summary.csv) | Separate indicators and shortlist coverage for each role |
| [outputs/matched_members.csv](outputs/matched_members.csv) | Rate differences between roles for the 46 matches |
| [tests/test_analysis.py](tests/test_analysis.py) | Data quality, independent recomputation, role separation and rebuild checks |
| [INTERVIEW.md](INTERVIEW.md) | Walkthrough, résumé wording and an extension exercise |

Columns ending in `_mn` are in millions. Columns ending in `_pct` use a 0–100 scale, so 0.42 represents 0.42%. The `gap_pp` field is the remitter rate minus the beneficiary rate in percentage points. The `top_three_stable` flag equals 1 when the rounding check passes.

## Source and limits

[National Payments Corporation of India, UPI Ecosystem Statistics](https://www.npci.org.in/what-we-do/upi/upi-ecosystem-statistics), August 2025, top 50 remitter and beneficiary member tables. The site may open on a newer month. The included JSON preserves the published common numeric fields, source order and member labels for the historical month. Reversal and pending confirmation fields are excluded from the analysis.

Technical declines include issues such as system or network unavailability. Business declines include events such as an invalid PIN or a transaction limit. The data cannot identify unique users, separate retries, establish responsibility or measure losses. The slider assumes an equal relative improvement in the chosen members at fixed volume. Its output is a hypothetical scenario. No intervention or observed reduction is claimed.
