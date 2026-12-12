"""Stage 0: list raw files, check each folder has 1 CSV + 1 XLSX, peek at contents."""
from pathlib import Path
import hashlib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
EXPECTED = [
    "A_population_2022", "B_bloodbanks_2023", "B_bloodbanks_2024",
    "C_emergency_2023_v1", "C_emergency_2023_v2",
    "D_infectious_2023_part1", "D_infectious_2023_part2", "D_infectious_2023_part3",
]

def read_csv(path):
    for enc in ("utf-8-sig", "utf-8", "cp1256"):
        try:
            return pd.read_csv(path, encoding=enc, dtype=str), enc
        except UnicodeDecodeError:
            continue
    raise ValueError(f"cannot decode {path}")

rows = []
for folder in EXPECTED:
    d = RAW / folder
    files = sorted(d.glob("*")) if d.exists() else []
    csvs = [f for f in files if f.suffix.lower() == ".csv"]
    xlsxs = [f for f in files if f.suffix.lower() == ".xlsx"]
    others = [f for f in files if f not in csvs + xlsxs]
    status = "OK" if len(csvs) == 1 and len(xlsxs) == 1 and not others else "CHECK"
    for f in files:
        info = {"folder": folder, "file": f.name, "ext": f.suffix.lower(),
                "bytes": f.stat().st_size,
                "sha256_12": hashlib.sha256(f.read_bytes()).hexdigest()[:12],
                "folder_status": status}
        if f.suffix.lower() == ".csv":
            df, enc = read_csv(f)
            info.update(encoding=enc, sheets="", rows=len(df), cols=df.shape[1])
        elif f.suffix.lower() == ".xlsx":
            xl = pd.ExcelFile(f)
            sheet_names = xl.sheet_names
            df = pd.read_excel(f, sheet_name=0, dtype=str)
            info.update(encoding="", sheets=";".join(xl.sheet_names), rows=len(df), cols=df.shape[1])
        rows.append(info)
    if not d.exists():
        rows.append({"folder": folder, "file": "(folder missing)", "folder_status": "MISSING"})

extra = [p.name for p in RAW.iterdir() if p.name not in EXPECTED]
inv = pd.DataFrame(rows)
out = ROOT / "data" / "metadata" / "file_inventory.csv"
inv.to_csv(out, index=False, encoding="utf-8-sig")
pd.set_option("display.width", 220, "display.max_columns", 20, "display.max_colwidth", 60)
print(inv.drop(columns=["sha256_12"]).to_string(index=False))
print("\nUnexpected items in data/raw:", extra or "none")
print("Saved:", out.relative_to(ROOT))
