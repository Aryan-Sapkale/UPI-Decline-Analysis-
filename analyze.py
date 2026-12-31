"""Rebuild a local UPI operations case study from the included NPCI extract."""
import argparse
import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "data" / "npci_2025_08.json"
ROLES = ("remitter", "beneficiary")
RATE_FIELDS = {
    "approved": "approved_pct",
    "business_decline": "business_pct",
    "technical_decline": "technical_pct",
}


def clean(snapshot):
    """Keep the two reporting roles separate while aligning their common fields."""
    if snapshot["month"] != "2025-08":
        raise ValueError("This case study expects the August 2025 release.")
    groups = []
    for role in ROLES:
        frame = pd.DataFrame(snapshot[role])
        if len(frame) != 50 or sorted(frame["source_rank"]) != list(range(1, 51)):
            raise ValueError(f"Expected each source rank from 1 to 50 in {role}")
        frame["role"] = role
        groups.append(frame)
    data = pd.concat(groups, ignore_index=True)
    data["month"] = snapshot["month"]
    data["member"] = data["member"].astype("string").str.split().str.join(" ")
    data["member_key"] = data["member"].str.casefold()
    if data["member_key"].isna().any() or data["member_key"].eq("").any():
        raise ValueError("Missing member name")
    if data.duplicated(["month", "role", "member_key"]).any():
        raise ValueError("Duplicate member in one role")
    volumes = data["volume_mn"].astype("string")
    if not volumes.str.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)\.\d{2}", na=False).all():
        raise ValueError("Invalid volume or precision")
    data["volume_mn"] = pd.to_numeric(volumes.str.replace(",", "", regex=False))
    if not data["volume_mn"].gt(0).all():
        raise ValueError("Volumes must be positive")
    for raw, name in RATE_FIELDS.items():
        values = data.pop(raw).astype("string")
        # NPCI displays one business decline rate to three decimal places.
        pattern = r"\d+\.\d{2,3}%" if name == "business_pct" else r"\d+\.\d{2}%"
        if not values.str.fullmatch(pattern, na=False).all():
            raise ValueError(f"Missing or malformed percentage in {raw}")
        data[name] = pd.to_numeric(values.str.rstrip("%"))
        if not data[name].between(0, 100).all():
            raise ValueError(f"Out-of-range percentage in {raw}")
    # Three rates can be independently rounded. Never normalize away the gap.
    gap = data[list(RATE_FIELDS.values())].sum(axis=1).sub(100).abs()
    if gap.max() > 0.0150001:
        raise ValueError("Reported outcome shares do not reconcile within rounding")
    return data


def populate(db, data):
    data.to_sql("member_stats", db, index=False, if_exists="fail")
    db.execute("CREATE UNIQUE INDEX idx_member ON member_stats(month, role, member_key)")
    db.executescript((ROOT / "sql" / "analysis.sql").read_text(encoding="utf-8"))
    db.commit()


def export_results(db, dest):
    queries = {
        "ranked": "SELECT * FROM ranked ORDER BY role DESC, count_rank",
        "role_summary": "SELECT * FROM role_summary ORDER BY role DESC",
        "matched_members": "SELECT * FROM matched_members ORDER BY ABS(gap_pp) DESC",
    }
    report = {}
    for name, query in queries.items():
        frame = pd.read_sql_query(query, db)
        if "member_key" in frame:
            frame = frame.drop(columns="member_key")
        # Keep source rates in percentage points, with estimates in millions.
        frame.round(10).to_csv(dest / f"{name}.csv", index=False, encoding="utf-8-sig")
        report[name] = frame.to_dict(orient="records")
    template = (ROOT / "report" / "template.html").read_text(encoding="utf-8")
    payload = json.dumps(report, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    if template.count("__CASE_DATA__") != 1:
        raise ValueError("Missing or repeated data placeholder in the template")
    (dest / "UPI-Report.html").write_text(template.replace("__CASE_DATA__", payload), encoding="utf-8")
    return report


def build(out):
    data = clean(json.loads(SOURCE.read_text(encoding="utf-8")))
    out.mkdir(parents=True, exist_ok=True)
    # Stage writes so that a failed query does not replace a working report.
    with TemporaryDirectory(dir=out) as temp:
        stage = Path(temp)
        db = sqlite3.connect(stage / "upi.sqlite")
        try:
            populate(db, data)
            result = export_results(db, stage)
        finally:
            db.close()
        for f in stage.iterdir():
            f.replace(out / f.name)
    return result


def show_queries(path):
    db = sqlite3.connect(path)
    try:
        query = ""
        for line in (ROOT / "sql" / "questions.sql").read_text(encoding="utf-8").splitlines():
            query += line + "\n"
            if sqlite3.complete_statement(query):
                print(pd.read_sql_query(query, db).to_string(index=False), end="\n\n")
                query = ""
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", action="store_true", help="Print answers to four SQL questions")
    args = parser.parse_args()
    output = ROOT / "outputs"
    results = build(output)
    for row in results["role_summary"]:
        print(f"{row['role'].title()}: {row['members']} members, "
              f"{row['weighted_pct']:.3f}% weighted technical decline rate, "
              f"{row['by_count_pct']:.2f}% of estimated declines in the top three.")
    print(f"Open {output / 'UPI-Report.html'}\n")
    if args.queries:
        show_queries(output / "upi.sqlite")
