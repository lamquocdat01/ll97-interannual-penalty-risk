"""N09 S0c C1 — kiểm kê sheet, số dòng, tên cột thật (KHÔNG tính thống kê). Ghi s0/columns_by_year.csv + _data/N09/raw_parquet/CY*.parquet."""
import sys, re
from pathlib import Path
import pandas as pd

RAW = Path(r"D:\NEW60\_data\N09\raw"); OUT = Path(r"D:\NEW60\_data\N09\raw_parquet"); OUT.mkdir(exist_ok=True)
S0 = Path(r"D:\NEW60\02 Working\N09_LL97-compliance-interannual-uncertainty\s0")
FILES = {2014: "2015_nyc_cy2014__ll84_disclosure_data.xlsx", 2015: "nyc_benchmarking_disclosure_data_reported_in_2016.xlsx",
         2016: "nyc_benchmarking_disclosure_data_reported_in_2017.xlsb", 2017: "nyc_benchmarking_disclosure_2017_consumption_data.xlsx"}
ROLE = [("bbl", r"\bBBL\b|Borough, Block"), ("bin", r"\bBIN\b|Building Identification"), ("pmid", r"Property Id|Portfolio Manager.*ID"),
        ("ptype", r"Primary Property Type|Largest Property Use Type$"), ("gfa", r"Floor Area|GFA"),
        ("elec", r"Electricity Use|Grid Purchase|Electricity.*\(kWh\)|Electricity.*kBtu"), ("gas", r"Natural Gas"),
        ("steam", r"Steam"), ("oil", r"Fuel Oil|Diesel"), ("est", r"[Ee]stimat|Data Quality|Default"), ("meter", r"Metered Areas"),
        ("year", r"Year Ending|Calendar Year|Generation Date"), ("eui", r"Site EUI"), ("ghg", r"GHG"), ("status", r"Status|Co-reported")]

rows = []
for cy, fn in FILES.items():
    p = RAW / fn
    eng = "pyxlsb" if fn.endswith(".xlsb") else "openpyxl"
    sheets = pd.read_excel(p, sheet_name=None, engine=eng, dtype=str)
    for sh, df in sheets.items():
        print(cy, fn, "| sheet:", sh, "| shape:", df.shape)
    big = max(sheets, key=lambda k: sheets[k].shape[0] * sheets[k].shape[1])
    df = sheets[big]
    df.columns = [str(c).strip() for c in df.columns]
    df.to_parquet(OUT / f"CY{cy}.parquet")
    for c in df.columns:
        roles = [r for r, pat in ROLE if re.search(pat, c)]
        rows.append({"cy": cy, "file": fn, "sheet": big, "n_rows": len(df), "column": c, "roles": ";".join(roles)})
cols = pd.DataFrame(rows)
cols.to_csv(S0 / "columns_by_year.csv", index=False, encoding="utf-8")
for cy in FILES:
    print(f"\n== CY{cy} (n_rows={cols[cols.cy==cy].n_rows.iloc[0]}) ==")
    print(" | ".join(cols[cols.cy == cy].column))
