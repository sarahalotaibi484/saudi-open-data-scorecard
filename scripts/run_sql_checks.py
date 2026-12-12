"""Stage 4: run the SQL quality checks and show they match the Python results.

Steps
  1. read the as-of date used by the Python scorecard (so timeliness is measured on the same day)
  2. rebuild data/processed/scorecard.db (scripts/load_sqlite.py)
  3. create the cleaning views (sql/00_views.sql)
  4. run sql/01..05 (one file per dimension) -> table sql_rule_results
  5. run sql/06_scorecard.sql -> dimension and overall scores
  6. compare with data/processed/scorecard_detail.csv and scorecard.csv

Tolerances
  rule scores : Python stores them rounded to 1 decimal, SQL keeps full precision -> difference <= 0.05
  dimensions  : Python averages the *rounded* rule scores, SQL the unrounded ones  -> difference <= 0.1
  rank        : must be identical
"""
from pathlib import Path
import sqlite3
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from load_sqlite import build  # noqa: E402

SQL = ROOT / "sql"
OUT = ROOT / "data" / "processed"
DIMENSION_FILES = ["01_completeness.sql", "02_validity.sql", "03_uniqueness.sql",
                   "04_consistency.sql", "05_timeliness.sql"]

py_detail = pd.read_csv(OUT / "scorecard_detail.csv", encoding="utf-8-sig")
py_score = pd.read_csv(OUT / "scorecard.csv", encoding="utf-8-sig")
as_of = py_detail["as_of"].iloc[0]

db = build(as_of)
with sqlite3.connect(db) as con:
    con.executescript((SQL / "00_views.sql").read_text(encoding="utf-8"))
    sql_detail = pd.concat([pd.read_sql((SQL / f).read_text(encoding="utf-8"), con) for f in DIMENSION_FILES],
                           ignore_index=True)
    sql_detail.to_sql("sql_rule_results", con, index=False, if_exists="replace")
    sql_score = pd.read_sql((SQL / "06_scorecard.sql").read_text(encoding="utf-8"), con)

# ---- rule level -------------------------------------------------------------
rules = py_detail.merge(sql_detail, on=["dataset", "dimension", "rule"], how="outer",
                        suffixes=("_python", "_sql"), indicator=True)
both_na = rules["score_python"].isna() & rules["score_sql"].isna()
rules["abs_diff"] = (rules["score_python"] - rules["score_sql"]).abs()
rules["match"] = both_na | (rules["abs_diff"] <= 0.05 + 1e-9)
rules = rules[["dataset", "dimension", "rule", "score_python", "score_sql", "abs_diff", "match",
               "detail_python", "detail_sql", "_merge"]]
rules.to_csv(OUT / "sql_vs_python_rules.csv", index=False, encoding="utf-8-sig")

# ---- scorecard level ----------------------------------------------------------
cols = ["Completeness", "Validity", "Uniqueness", "Consistency", "Timeliness", "Overall"]
py = py_score.set_index("dataset")[cols + ["Rank"]]
sq = sql_score.set_index("dataset").rename(columns=lambda c: c.capitalize())[cols + ["Rank"]]
card = py.merge(sq, left_index=True, right_index=True, suffixes=("_python", "_sql"))
card["max_abs_diff"] = pd.concat([(card[f"{c}_python"] - card[f"{c}_sql"]).abs() for c in cols], axis=1).max(axis=1)
card["rank_match"] = card["Rank_python"] == card["Rank_sql"]
card["match"] = (card["max_abs_diff"] <= 0.1 + 1e-9) & card["rank_match"]
card.reset_index().to_csv(OUT / "sql_vs_python_scorecard.csv", index=False, encoding="utf-8-sig")

# ---- report --------------------------------------------------------------------
pd.set_option("display.width", 200, "display.max_columns", 20)
print(f"\nAs-of date: {as_of}")
print(f"Rule results: {int(rules['match'].sum())}/{len(rules)} match "
      f"(rows only in one side: {int((rules['_merge'] != 'both').sum())}), "
      f"largest difference {rules['abs_diff'].max():.4f}")
summary = (rules.groupby("dimension")
           .agg(rules=("match", "size"), matching=("match", "sum"), max_abs_diff=("abs_diff", "max")))
print(summary.to_string())
if not rules["match"].all():
    print("\nMISMATCHES:")
    print(rules.loc[~rules["match"], ["dataset", "rule", "score_python", "score_sql", "detail_python", "detail_sql"]].to_string())

print(f"\nScorecard: {int(card['match'].sum())}/{len(card)} datasets match (dimensions within 0.1, same rank)")
print(card[["Overall_python", "Overall_sql", "Rank_python", "Rank_sql", "max_abs_diff", "match"]].to_string())
print("\nSaved data/processed/sql_vs_python_rules.csv and sql_vs_python_scorecard.csv")
