# ll97-interannual-penalty-risk

Code, derived tables and the pre-registered analysis plan for the paper
"Compliant this year, fined the next: interannual variability and penalty risk under New York City's Local Law 97" (Dat Lam Quoc).

**Evidence labels.**
- Results on NYC LL84 calendar years 2015–2017 are **exploratory**.
- City-owned building results are a **pre-registered fallback with a hypothetical p85 threshold**.
- Hypotheses H1–H6 for 2022–2024 are **pre-registered, not yet tested**.

## What is (and is not) here
| Included | Not included |
|---|---|
| Analysis code (`code/`, `P2/`, `P3/code/`) | Raw source data (public; download below) |
| Derived result tables (`s0/`, `P0/`, `P1/`, `P2/`, `P3/tables/`) and figures (`P3/figs/`) | Building identifiers (tables are aggregates) |
| Frozen analysis plan `P2/PREREG_P2_N09.md` (Vietnamese, original) with its SHA-256, run lock and deviation log | Papers or third-party PDFs |

Comments, labels in some result tables, and the plan, run lock and deviation log are in Vietnamese, the working language of the project. Appendix A of the paper gives an English translation of the hypotheses.

## Pre-registration
- `P2/PREREG_P2_N09.md` SHA-256 `962b5b7a056b38f179e1d7ea6461ee0c25bc761314be68dee091c7aaf30cb052`, hashed 2026-12-03 10:25:39 (UTC+7), see `P2/PREREG_P2_N09.hashtime.txt`.
- The hash was computed by the author; the plan was **not** deposited with a third-party registry. Independent evidence of timing is this repository's commit history.
- Check: `sha256sum -c SHA256SUMS.txt`.

**Locked files** (`P2/RUN_LOCK_N09.md`), copied verbatim so that their hashes can be checked:

| File | SHA-256 |
|---|---|
| `P2/run_h1_h6.py` | `6d58a0a4943f…` |
| `P2/check_inputs.py` | `6a09a47af070…` |
| `code/p2_common.py` | `a8362e4f4e42…` |
| `code/p1_common.py` | `b7a14e58a862…` |
| `code/p1_tail.py` | `d1cd232822ce…` |
| `code/p1_model.py` | `e3d88c4e88ea…` |
| `code/p1_rules.py` | `d8b0eccf5b89…` |
| `code/p0_pilot.py` | `bb9a3437349e…` |
| `s0/limits_espm.csv` | `e778eac9b1fc…` |

The locked files contain one machine-specific line each (`ROOT = Path(r"D:\NEW60")` or the `_data` path). To run elsewhere, either recreate the layout below under that root, or edit that line only and record the edit in `P2/DEVIATIONS_N09.md`.

## Folder layout expected by the code
```
<ROOT>/
  _data/N09/raw/                 LL84 files CY2014–2017, cbl_cy25.xlsx, later LL84_CY2022.csv … (see data_sources.csv)
  _data/N09/raw/dof/             city-owned (DOF) annual reports 2017–2025
  _data/N09/weather/             GSOM_USW00094728.csv
  02 Working/N09_LL97-compliance-interannual-uncertainty/   this repository
```

## 1. Get the source data
Download each file in `data_sources.csv` from its URL (NYC Mayor's Office / DOB / DOF pages and NOAA NCEI) into the listed path. Check its SHA-256; the hashes are those at download (3 December 2026). The city may update files.

## 2. Reproduce the exploratory results and the paper's figures and tables
Python 3.11+ with numpy, pandas, scipy, matplotlib, openpyxl, pyxlsb and pyarrow.
```
python code/s0c_columns.py        # raw LL84 → _data/N09/raw_parquet/
python code/s0c_panel.py          # stable-building panel
python code/s0c_compute.py        # s0/ tables
python code/p0_pilot.py           # tail classes (P0/)
python code/p1_scope.py; python code/p1_metrics.py; python code/p1_rules.py; python code/p1_model.py; python code/p1_common_shock.py
python code/p1_selfcheck.py       # re-runs P1 and compares with the stored tables
python code/p2_seen_ref.py; python code/p2_dof.py; python code/p2b_figs_explore.py
python P3/code/make_all.py        # Figures 1–6 and Tables (P3/figs, P3/tables)
python P4/code/p4fix_tables.py    # per-pair quantities and surprise penalties by size (P4/tables_fix)
```
Bootstrap: 2,000 resamples of buildings, seed 20261203.

## 3. Test H1–H6 when CY2022–2024 data are available
1. Put `LL84_CY2022.csv`, `LL84_CY2023.csv` and `LL84_CY2024.csv` in `_data/N09/raw/` and record each file's URL and download time in `_data/N09/raw/SOURCES.txt`.
2. Run:
```
cd P2
python check_inputs.py            # checks names, SOURCES.txt, hashes of the plan and of the locked script
python run_h1_h6.py --set main    # run ONCE; writes P2/main/
```
3. If CY2018–2019 files are also available, run `python run_h1_h6.py --set near` (pair 2018→2019 only, as in the plan).
4. Only the column mapping `ROLES` in `run_h1_h6.py` may be edited, and only if the run reports missing columns. Record any edit in `P2/DEVIATIONS_N09.md`.

## Licence
Code: MIT (see `LICENSE`). Derived tables and figures: CC BY 4.0. Source data remain under the terms of their publishers.
