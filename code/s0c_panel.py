"""N09 S0c C2 — dựng panel CY2015–2017 theo PREREG + ADDENDUM1 (lùi về 2015–17 vì CY2014 không có tiêu thụ theo nhiên liệu).
Khoá ghép: BBL 10 chữ số (CY2015 không có Property Id). Ra: _data/N09/panel_2014_2017.parquet (dạng dài, kèm cờ lọc),
s0/filter_counts.csv, s0/limits_espm.csv. Tham số: --gfa 0.05 --dedup strict|identical  (độ nhạy ghi file có hậu tố).
"""
import re, sys, argparse
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(r"D:\NEW60"); RP = ROOT / "_data" / "N09" / "raw_parquet"
S0 = ROOT / "02 Working" / "N09_LL97-compliance-interannual-uncertainty" / "s0"
YEARS = [2015, 2016, 2017]
KBTU_PER_KWH = 3.412  # ESPM / định nghĩa 1 kWh = 3,412 kBtu
# hệ số tCO2e/kBtu (điện tCO2e/kWh) — B1_SOURCES_N09.md; #1 và propane: R1 tr. 11 bảng (d)(3)(i)a
COEF = {"p1": dict(elec=0.000288962, gas=0.00005311, oil2=0.00007421, oil4=0.00007529, steam=0.00004493, diesel=0.00007421, oil1=0.00007350, propane=0.00006425),
        "p2": dict(elec=0.000145, gas=0.00005311, oil2=0.00007421, oil4=0.00007529, steam=0.0000432, diesel=0.00007421, oil1=0.00007350, propane=0.00006425)}
FUELCOL = {"elec": "Electricity Use - Grid Purchase (kBtu)", "gas": "Natural Gas Use (kBtu)", "oil2": "Fuel Oil #2 Use (kBtu)",
           "oil4": "Fuel Oil #4 Use (kBtu)", "steam": "District Steam Use (kBtu)", "diesel": "Diesel #2 Use (kBtu)",
           "oil1": "Fuel Oil #1 Use (kBtu)", "propane": "Propane Use (kBtu)"}
NOCOEF = {"oil56": "Fuel Oil #5 & 6 Use (kBtu)", "dhw": "District Hot Water Use (kBtu)", "dcw": "District Chilled Water Use (kBtu)"}
BBLCOL = {2015: "NYC Borough, Block and Lot (BBL)", 2016: "BBL - 10 digits", 2017: "BBL - 10 digits"}
GFACOL = {2015: "Property GFA - Self-reported (ft²)", 2016: "Property GFA - Self-Reported (ft²)", 2017: "Self-Reported Gross Floor Area (ft²)"}


def limits():
    t = (ROOT / "_data" / "N09" / "fulltext" / "NYC_1RCNY_103-14.txt").read_text(encoding="utf-8")
    t = re.sub(r"\n=== PAGE \d+ ===\n", "\n", t)
    def table(a, b):
        seg = t[t.index(a):t.index(b)]
        seg = seg.split("tCO2e per sf", 1)[1]
        out, buf = {}, ""
        for line in seg.splitlines():
            line = line.strip()
            if not line:
                continue
            m = re.match(r"^(.*?)\s*(0\.\d+)$", line)
            if m:
                out[(buf + " " + m.group(1)).strip()] = float(m.group(2)); buf = ""
            else:
                buf = (buf + " " + line).strip()
        return out
    l1 = table("ESPM Property Type 2024 – 2029", "(ii)  For purposes of reporting for calendar years 2024 and 2025")
    l2 = table("ESPM Property Type 2030 – 2034", "(iv) For the purposes of reporting for calendar years 2035")
    L = pd.DataFrame({"L_p1": pd.Series(l1), "L_p2": pd.Series(l2)})
    L.index.name = "espm_type"
    assert len(L) == 60 and L.notna().all().all(), (len(L), L[L.isna().any(axis=1)])
    return L


def num(s):
    return pd.to_numeric(s, errors="coerce")


def load(cy, dedup):
    d = pd.read_parquet(RP / f"CY{cy}.parquet")
    d.columns = [c.replace("\ufffd", "²") for c in d.columns]
    n0 = len(d)
    if cy == 2015:  # Secondary co-reported: dữ liệu nằm ở dòng Primary
        d = d[~d["Co-reported BBL Status"].fillna("").str.strip().eq("Secondary")]
    out = pd.DataFrame({"bbl": d[BBLCOL[cy]].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)})
    out["ptype"] = d["Primary Property Type - Self Selected"].astype(str).str.strip()
    out["largest"] = d["Largest Property Use Type"].astype(str).str.strip()
    out["gfa"] = num(d[GFACOL[cy]])
    out["site_eui"] = num(d["Site EUI (kBtu/ft²)"]); out["wn_site_eui"] = num(d["Weather Normalized Site EUI (kBtu/ft²)"])
    for f, c in {**FUELCOL, **NOCOEF}.items():
        out[f] = num(d[c]).fillna(0.0) if c in d else 0.0
    out["elec"] = out["elec"] / KBTU_PER_KWH  # -> kWh
    out["metered"] = d["Metered Areas (Energy)"].astype(str).str.strip()
    out["year"] = cy
    out = out[out.bbl.str.fullmatch(r"[1-5]\d{9}")]
    n_valid = len(out)
    key = ["bbl", "ptype", "gfa"] + list(FUELCOL) + list(NOCOEF)
    if dedup == "identical":
        out = out.drop_duplicates(subset=key)
    dup = out.bbl.duplicated(keep=False)
    return out, dict(year=cy, rows_file=n0, rows_valid_bbl=n_valid, dup_bbl_rows=int(dup.sum()), dup_bbls=out.loc[dup, "bbl"].nunique())


def main(gfa_tol=0.05, dedup="strict", tag=""):
    L = limits(); L.to_csv(S0 / "limits_espm.csv")
    frames, inv = [], []
    for cy in YEARS:
        x, info = load(cy, dedup); frames.append(x); inv.append(info)
    long = pd.concat(frames, ignore_index=True)
    # EUI p1/p99 theo (loại, năm) trên toàn bộ dòng hợp lệ của năm đó
    q = long.groupby(["year", "ptype"]).site_eui.quantile([0.01, 0.99]).unstack()
    q.columns = ["eui_p1", "eui_p99"]
    long = long.join(q, on=["year", "ptype"])
    for p in ("p1", "p2"):
        long[f"E_{p}"] = sum(long[f] * c for f, c in COEF[p].items())
    counts = []
    def rec(step, ids):
        sub = long[long.bbl.isin(ids) & (long.year == 2017)].drop_duplicates("bbl")
        row = {"step": step, "n_all": len(ids)}
        row.update(sub.ptype.value_counts().head(12).add_prefix("n_").to_dict())
        counts.append(row)
    present = set.intersection(*[set(long.loc[long.year == y, "bbl"]) for y in YEARS]); rec("1_co_mat_du_3_nam_2015_2017", present)
    dupb = set(long.loc[long.duplicated(["bbl", "year"], keep=False), "bbl"])
    ids = present - dupb; rec("2_bo_nhom_trung_BBL_trong_nam", ids)
    w = long[long.bbl.isin(ids)].set_index(["bbl", "year"]).unstack("year")
    ids = set(w.index[(w["ptype"].nunique(axis=1) == 1)]); rec("3_cung_loai_toa_chinh", ids)
    g = w["gfa"]; ok = (g.min(axis=1) > 0) & (g.max(axis=1) / g.min(axis=1) - 1 <= gfa_tol)
    ids &= set(w.index[ok]); rec(f"4_GFA_lech_<={gfa_tol:.0%}", ids)
    nc = sum((w[f] > 0).astype(int) for f in NOCOEF).max(axis=1) > 0
    ids &= set(w.index[~nc]); rec("4b_bo_toa_dung_nhien_lieu_chua_co_he_so(#5&6,DHW,DCW)", ids)
    E = w["E_p1"]; bad = pd.Series(False, index=w.index)
    for f, c in COEF["p1"].items():
        share = (w[f] * c) / E.replace(0, np.nan)
        pres = w[f] > 0
        bad |= (pres.any(axis=1) & ~pres.all(axis=1)) & (share.max(axis=1) > 0.05)
    ids &= set(w.index[~bad]); rec("5_cung_tap_nhien_lieu", ids)
    tot = sum(w[f] for f in list(COEF["p1"]))
    okeui = (tot > 0).all(axis=1) & ((w["site_eui"] >= w["eui_p1"]) & (w["site_eui"] <= w["eui_p99"])).all(axis=1)
    ids &= set(w.index[okeui]); rec("6_tieu_thu>0_va_EUI_trong_[p1,p99]", ids)
    long["in_panel"] = long.bbl.isin(ids)
    # loại ESPM dùng cho giới hạn: loại chính nếu có trong bảng, nếu không dùng Largest Property Use Type (năm 2017)
    lt = long[long.year == 2017].drop_duplicates("bbl").set_index("bbl")
    lim_type = lt.ptype.where(lt.ptype.isin(L.index), lt.largest.where(lt.largest.isin(L.index)))
    long["limit_type"] = long.bbl.map(lim_type)
    long = long.join(L, on="limit_type")
    for p in ("p1", "p2"):
        long[f"I_{p}"] = long[f"E_{p}"] / long["gfa"]
    inpan = long[long.in_panel & (long.year == 2017)]
    counts.append({"step": "6b_trong_panel_co_gioi_han_ESPM", "n_all": int(inpan.L_p1.notna().sum())})
    fc = pd.DataFrame(counts)
    inv = pd.DataFrame(inv)
    sfx = tag
    fc.to_csv(S0 / f"filter_counts{sfx}.csv", index=False, encoding="utf-8")
    if not tag:
        inv.to_csv(S0 / "inventory_by_year.csv", index=False, encoding="utf-8")
    long.to_parquet(ROOT / "_data" / "N09" / f"panel_2014_2017{sfx}.parquet")
    print(inv.to_string()); print(fc[["step", "n_all"]].to_string())
    return long


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--gfa", type=float, default=0.05); a.add_argument("--dedup", default="strict"); a.add_argument("--tag", default="")
    o = a.parse_args(); main(o.gfa, o.dedup, o.tag)
