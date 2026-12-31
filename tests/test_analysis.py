"""Run from the project root with python -m unittest discover -s tests -v."""
import copy
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from analyze import SOURCE, build, clean, populate


class UpiChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SOURCE.read_text(encoding="utf-8"))
        cls.data = clean(cls.raw)
        cls.db = sqlite3.connect(":memory:")
        cls.db.row_factory = sqlite3.Row
        populate(cls.db, cls.data)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_grain_and_join(self):
        self.assertEqual(len(self.data), 100)
        self.assertEqual(self.data.member_key.nunique(), 54)
        n = self.db.execute("SELECT COUNT(*) FROM matched_members").fetchone()[0]
        self.assertEqual(n, 46)
        self.assertEqual(self.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_reject_duplicate_even_if_spacing_changes(self):
        data = copy.deepcopy(self.raw)
        data["remitter"][1]["member"] = " state   bank of india "
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            clean(data)

    def test_missing_rate_is_not_zero(self):
        data = copy.deepcopy(self.raw)
        data["remitter"][0]["technical_decline"] = None
        with self.assertRaisesRegex(ValueError, "malformed"):
            clean(data)

    def test_invalid_share_total(self):
        data = copy.deepcopy(self.raw)
        data["beneficiary"][0]["approved"] = "92.00%"
        with self.assertRaisesRegex(ValueError, "reconcile"):
            clean(data)

    def test_unusual_precision(self):
        row = self.data.query("role == 'beneficiary' and source_rank == 27").iloc[0]
        self.assertAlmostEqual(row.business_pct, 0.963)
        self.assertAlmostEqual(self.data.query("role == 'remitter'").volume_mn.max(), 5368.74)

    def test_weighted_rates_recomputed_from_raw(self):
        for summary in self.db.execute("SELECT * FROM role_summary"):
            rows = self.raw[summary["role"]]
            volumes = [float(r["volume_mn"].replace(",", "")) for r in rows]
            td = [v * float(r["technical_decline"][:-1]) / 100 for v, r in zip(volumes, rows)]
            self.assertAlmostEqual(sum(volumes), summary["volume_mn"])
            self.assertAlmostEqual(sum(td), summary["technical_mn"])
            self.assertAlmostEqual(100 * sum(td) / sum(volumes), summary["weighted_pct"])
            self.assertAlmostEqual(100 * sum(sorted(td)[-3:]) / sum(td), summary["by_count_pct"])
            self.assertEqual(summary["top_three_stable"], 1)
            self.assertGreater(summary["by_count_pct"], summary["by_rate_pct"])

    def test_known_remitter_example(self):
        row = self.db.execute("SELECT * FROM ranked WHERE role='remitter' AND source_rank=1").fetchone()
        self.assertAlmostEqual(row["technical_mn"], 5368.74 * 0.0042)
        self.assertEqual((row["count_rank"], row["rate_rank"]), (2, 29))
        s = self.db.execute("SELECT * FROM role_summary WHERE role='remitter'").fetchone()
        self.assertAlmostEqual(s["by_count_mn"], 57.938028)
        self.assertAlmostEqual(s["by_rate_mn"], 31.452773)
        self.assertEqual(s["members_to_80"], 13)

    def test_shares_and_ranks_per_role(self):
        for role in ("remitter", "beneficiary"):
            rows = list(self.db.execute("SELECT * FROM ranked WHERE role=? ORDER BY count_rank", (role,)))
            self.assertAlmostEqual(sum(x["share_pct"] for x in rows), 100)
            self.assertAlmostEqual(rows[-1]["cumulative_pct"], 100)
            self.assertEqual(sorted(x["rate_rank"] for x in rows), list(range(1, 51)))
            self.assertTrue(all(x["low_mn"] <= x["technical_mn"] <= x["high_mn"] for x in rows))
            self.assertTrue(all(x["cumulative_pct"] <= y["cumulative_pct"] for x, y in zip(rows, rows[1:])))

    def test_html_payload_and_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            build(base)
            result = build(base)
            html = (base / "UPI-Report.html").read_text(encoding="utf-8")
            payload = html.split('type="application/json">')[1].split("</script>")[0]
            self.assertEqual(json.loads(payload), result)
            self.assertEqual(len(result["ranked"]), 100)
            self.assertEqual(len(list(base.iterdir())), 5)


if __name__ == "__main__":
    unittest.main()
