"""N09 P2 Việc 2 — dự phòng DOF (toà thành phố), theo prereg P2 mục 10 và P2/COLUMN_MAP.md.
I = GHG Emissions Intensity (kgCO2e/ft²) do file báo (không có nhiên liệu tách, không có GFA). Nhãn năm = CY (kiểm: file 2017 khớp LL84 CY2017; COLUMN_MAP mục D).
Khúc chính: 2017–19 (T = 3) và 2023–25 (T = 3); độ nhạy: 2022–25 (T = 4, KHÔNG hợp lệ: cột GHG file 2022 bất thường).
Ra P2/dof_ratios.csv, P2/dof_tail.csv, P2/dof_flips.csv, P2/dof_filter_counts.csv. Không tiền phạt, không D3, không kết luận H1–H5."""
import argparse, glob
from pathlib import Path
import numpy as np, pandas as pd
import p1_common as c, p2_common as q
from p1_tail import classify_window

RAW = Path(r"D:\NEW60\_data\N09\raw\dof")
FILES = {2017: "2017_energy_benchmarking_results.xlsx", 2018: "2018-annual-municipal-report.xlsx", 2019: "annual-municipal-report-2019.xlsx", 2020: "annual-municipal-report-2020.xlsx",
         2021: "annual-municipal-report-2021.xlsx", 2022: "2022-annual-LL84-municipal-report.xlsx", 2023: "2023-annual-ll84-municipal-report.xlsx",
         2024: "2024-annual-ll84-municipal-report.xlsx", 2025: "2025-annual-ll84-municipal-report.xlsx"}
CHUNKS = {"2017–19 (chính)": [2017, 2018, 2019], "2023–25 (chính)": [2023, 2024, 2025], "2022–25 (độ nhạy, T = 4)": [2022, 2023, 2024, 2025]}
HEAD = "Dự phòng DOF toà thành phố (prereg P2 mục 10). Quần thể khác tập chính; I = GHG intensity ESPM do file báo; ngưỡng L_hyp là GIẢ ĐỊNH, không phải giới hạn LL97."


def load_year(y):
    v = pd.read_excel(RAW / FILES[y], sheet_name=0, header=None, dtype=str)
    h = [i for i in range(10) if str(v.iloc[i, 0]).strip() == "Borough"][0]
    d = v.iloc[h + 1:].copy(); d.columns = ["boro", "block", "lot", "bin", "name", "agency", "s10", "seui10", "ghg10", "score", "seui", "ghgi"]
    d = d[d.boro.astype(str).str.strip().str.fullmatch(r"\d") == True].copy()
    d["bbl"] = d.boro.str.strip() + d.block.str.strip().str.zfill(5) + d.lot.str.strip().str.zfill(4)
    for k in ("seui", "ghgi"):
        d[k] = pd.to_numeric(d[k], errors="coerce")
    d["agency"] = d.agency.str.strip()
    return d[["bbl", "bin", "agency", "seui", "ghgi"]]


def panel(years, Y):
    cnt = []; dd = {}
    for y in years:
        d = Y[y]; n0 = d.bbl.nunique(); d = d[~d.bbl.duplicated(keep=False)]; dd[y] = d.set_index("bbl"); cnt.append((y, n0, len(d)))
    common = sorted(set.intersection(*[set(dd[y].index) for y in years]))
    P = pd.DataFrame(index=common)
    for y in years:
        P[f"I_{y}"] = dd[y].loc[common, "ghgi"]; P[f"S_{y}"] = dd[y].loc[common, "seui"]; P[f"ag_{y}"] = dd[y].loc[common, "agency"]
    steps = [("thô: BBL có ở năm đầu", int(cnt[0][1])), ("2. bỏ BBL trùng (năm đầu)", int(cnt[0][2])), ("1. có mặt đủ năm (sau bỏ trùng mọi năm)", len(P))]
    P = P[np.all([P[f"ag_{y}"] == P[f"ag_{years[0]}"] for y in years], axis=0)]; steps.append(("3*. cùng Agency", len(P)))
    P = P[np.all([P[f"I_{y}"] > 0 for y in years], axis=0) & np.all([P[f"S_{y}"] > 0 for y in years], axis=0)]
    P["agency"] = P[f"ag_{years[0]}"]; vc = P.agency.value_counts(); P["grp"] = np.where(P.agency.map(vc) >= 30, P.agency, "Khác")
    steps.append(("7a. GHG > 0, Source EUI > 0", len(P)))
    ok = np.ones(len(P), bool)
    for y in years:
        lo = P.groupby("grp")[f"S_{y}"].transform(lambda s: s.quantile(0.01)); hi = P.groupby("grp")[f"S_{y}"].transform(lambda s: s.quantile(0.99))
        ok &= (P[f"S_{y}"] >= lo).to_numpy() & (P[f"S_{y}"] <= hi).to_numpy()
    P = P[ok].copy(); vc = P.agency.value_counts(); P["grp"] = np.where(P.agency.map(vc) >= 30, P.agency, "Khác")
    steps.append(("7b. Source EUI trong [p1, p99] theo (nhóm, năm)", len(P)))
    return P, steps


def detr_lr(P, years):
    out = []
    for a, b in zip(years[:-1], years[1:]):
        lr = np.log(P[f"I_{b}"] / P[f"I_{a}"]); out.append((lr - lr.groupby(P.grp).transform("median")).to_numpy())
    return np.column_stack(out)


def ratio_stats(P, years):
    x = detr_lr(P, years); g = P.grp.to_numpy(); s = {k: 1.4826 * np.median(np.abs(x[g == k] - np.median(x[g == k]))) for k in np.unique(g)}
    sig = np.array([s[k] for k in g])[:, None]; xv = x.ravel()
    return {"sigma_ben": 1.4826 * np.median(np.abs(xv - np.median(xv))), "p2.5": np.quantile(xv, 0.025), "p97.5": np.quantile(xv, 0.975),
            "pct_ngoai_1.96sigma": 100 * (np.abs(x) > 1.96 * sig).mean()}


def flips(P, years, mask=None):
    P = P if mask is None else P[mask]; a0 = years[0]
    L = P.groupby("grp")[f"I_{a0}"].transform(lambda s: s.quantile(0.85)).to_numpy()
    r = q.obs_metrics([(P[f"I_{a}"].to_numpy(), P[f"I_{b}"].to_numpy(), L, np.ones(len(P))) for a, b in zip(years[:-1], years[1:])])
    return {"D1": r["D1"], "P_tren_khi_duoi": r["P_vuot_khi_dat"], "H6dof_P_duoi_khi_tren": r["H6_P_dat_khi_vuot"]}


def private_flips(D, mask_name):
    """Cùng định nghĩa L_hyp (p85 theo nhóm loại ở 2015) trên panel tư nhân 2015–17, I = cường độ LL97 kỳ 2024–29 — để so chuyển giao."""
    P = pd.DataFrame({f"I_{y}": D[f"I_p1_{y}"].to_numpy() for y in c.Y}); P["grp"] = D.grp.to_numpy()
    if mask_name == "lớp lõi":
        P = P[D.core.to_numpy()]
    return P


def classify_first_pairs(I, grp, k):
    """Như p1_tail.classify_window (không c/d/e), nhưng chỉ cặp t < k được tính là cực trị; các năm sau chỉ dùng để phân a/b."""
    n, T = I.shape; lr = np.diff(np.log(I), axis=1)
    med = np.column_stack([pd.Series(lr[:, t]).groupby(grp).transform("median").to_numpy() for t in range(T - 1)]); x = lr - med
    s = {g: 1.4826 * np.median(np.abs(x[grp == g] - np.median(x[grp == g]))) for g in np.unique(grp)}
    sig = np.array([s[g] for g in grp]); ext = np.abs(x) > 1.96 * sig[:, None]; ext[:, k:] = False
    fa = np.zeros(n, bool); fb = np.zeros(n, bool)
    for t in range(k):
        e = ext[:, t]; back = np.zeros(n, bool); keep = np.ones(n, bool)
        for s_ in (t + 2, t + 3):
            if s_ < T:
                back |= np.abs(I[:, s_] / I[:, t] - 1) <= 0.10; keep &= np.abs(I[:, s_] / I[:, t + 1] - 1) <= 0.10
        fa |= e & back; fb |= e & keep & ~back
    lab = np.full(n, "", dtype=object); anyx = ext.any(axis=1); lab[anyx] = "f"; lab[anyx & fb] = "b"; lab[anyx & fa] = "a"
    return pd.DataFrame({"class": lab})


def main(nboot, check):
    Y = {y: load_year(y) for y in FILES}; R, T_, F, CNT = [], [], [], []
    for cname, yrs in CHUNKS.items():
        P, steps = panel(yrs, Y)
        for s, n in steps:
            CNT.append({"khúc": cname, "bước": s, "n_bbl": n})
        r = c.boot_rows(lambda d: ratio_stats(d, yrs), P, nboot)
        for k in ("sigma_ben", "p2.5", "p97.5", "pct_ngoai_1.96sigma"):
            R.append({"khúc": cname, "nhóm": "tất cả", "đại lượng": k, "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": len(P), "n_cặp": len(yrs) - 1})
        x = detr_lr(P, yrs)
        for gname in sorted(P.grp.unique()):
            m = P.grp.to_numpy() == gname; xv = x[m].ravel()
            R.append({"khúc": cname, "nhóm": gname, "đại lượng": "sigma_ben", "value": 1.4826 * np.median(np.abs(xv - np.median(xv))), "n_bldg": int(m.sum()), "n_cặp": len(yrs) - 1})
        core = np.ones(len(P), bool)
        if len(yrs) >= 3:
            cl = classify_window(P[[f"I_{y}" for y in yrs]].to_numpy(), np.ones((len(P), len(yrs))), np.ones((len(P), len(yrs), 1), bool),
                                 np.zeros(len(P), bool), P.grp.to_numpy())
            e = cl[cl["class"] != ""]
            for k in "abcdef":
                T_.append({"khúc": cname, "T": len(yrs), "nhãn": k, "n": int((e["class"] == k).sum()), "pct_ca_cực_trị": 100 * (e["class"] == k).mean() if len(e) else np.nan})
            T_.append({"khúc": cname, "T": len(yrs), "nhãn": "tổng ca cực trị (% toà)", "n": len(e), "pct_ca_cực_trị": 100 * len(e) / len(P)})
            T_.append({"khúc": cname, "T": len(yrs), "nhãn": "f chỉ vì cặp cuối chưa phân", "n": int((e["class"].eq("f") & e.only_last_pair_undecided).sum()),
                       "pct_ca_cực_trị": 100 * (e["class"].eq("f") & e.only_last_pair_undecided).sum() / len(e) if len(e) else np.nan})
            core = (cl["class"] != "a").to_numpy()
        for lname, msk in (("toàn phân phối", np.ones(len(P), bool)), ("lớp lõi DOF (bỏ a)", core)):
            if lname.startswith("lớp lõi") and len(yrs) < 3:
                continue
            Pm = P[msk]; r = c.boot_rows(lambda d: flips(d, yrs), Pm, nboot)
            for k in ("D1", "P_tren_khi_duoi", "H6dof_P_duoi_khi_tren"):
                F.append({"nguồn": "DOF toà thành phố", "khúc": cname, "lớp": lname, "đại lượng": k, "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": len(Pm)})
    # T ≥ 4 thăm dò (prereg mục 10): 2017–21, cực trị chỉ xét ở cặp 2017→18, 2018→19; 2020–21 chỉ làm "năm sau" cho a/b
    yrs = [2017, 2018, 2019, 2020, 2021]; P, steps = panel(yrs, Y)
    for s_, n in steps:
        CNT.append({"khúc": "2017–21 (thăm dò T ≥ 4)", "bước": s_, "n_bbl": n})
    cl = classify_first_pairs(P[[f"I_{y}" for y in yrs]].to_numpy(), P.grp.to_numpy(), 2); e = cl[cl["class"] != ""]
    for k in "abf":
        T_.append({"khúc": "2017–21 (thăm dò T ≥ 4; cực trị chỉ ở 2 cặp đầu)", "T": 5, "nhãn": k, "n": int((e["class"] == k).sum()), "pct_ca_cực_trị": 100 * (e["class"] == k).mean() if len(e) else np.nan})
    T_.append({"khúc": "2017–21 (thăm dò T ≥ 4; cực trị chỉ ở 2 cặp đầu)", "T": 5, "nhãn": "tổng ca cực trị (% toà)", "n": len(e), "pct_ca_cực_trị": 100 * len(e) / len(P)})
    # đối chiếu panel tư nhân 2015–17, cùng định nghĩa L_hyp (đã nhìn)
    D = c.build()
    for lname in ("toàn phân phối", "lớp lõi"):
        Pp = private_flips(D, lname); r = c.boot_rows(lambda d: flips(d, c.Y), Pp, nboot)
        for k in ("D1", "P_tren_khi_duoi", "H6dof_P_duoi_khi_tren"):
            F.append({"nguồn": "panel tư nhân 2015–17 (đã nhìn)", "khúc": "2015–17", "lớp": lname + (" (bỏ a,c,e)" if lname == "lớp lõi" else ""), "đại lượng": k,
                      "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": len(Pp)})
    out = {"dof_ratios.csv": pd.DataFrame(R), "dof_tail.csv": pd.DataFrame(T_), "dof_flips.csv": pd.DataFrame(F), "dof_filter_counts.csv": pd.DataFrame(CNT)}
    if not check:
        for fn, df in out.items():
            with open(q.P2 / fn, "w", encoding="utf-8", newline="") as fh:
                fh.write(f"# {HEAD}\n"); df.to_csv(fh, index=False)
    pd.set_option("display.width", 250)
    for fn, df in out.items():
        print("==", fn); print(df.round(3).to_string())
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--nboot", type=int, default=c.NBOOT); a.add_argument("--check", action="store_true"); o = a.parse_args()
    main(o.nboot, o.check)
