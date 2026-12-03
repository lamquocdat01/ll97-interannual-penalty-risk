"""N09 S0c C3 — tính từ panel parquet theo PREREG + ADDENDUM1 (cửa sổ lùi CY2015–2017, năm cơ sở 2017).
Ra s0/: ratio_quantiles_by_type.csv, indeterminate_share.csv, status_flips.csv, k_metrics_bootstrap.csv, sensitivity.csv,
aux_compare.csv, fig_*.png (+ dữ liệu). Dùng: python s0c_compute.py [--nboot 2000] [--check]  (--check: không ghi file, in số K)
"""
import argparse, json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(r"D:\NEW60"); S0 = ROOT / "02 Working" / "N09_LL97-compliance-interannual-uncertainty" / "s0"
PEN = 268.0; SEED = 20261202; Y = [2015, 2016, 2017]


def wide(tag="", min_gfa=None):
    long = pd.read_parquet(ROOT / "_data" / "N09" / f"panel_2014_2017{tag}.parquet")
    p = long[long.in_panel & long.L_p1.notna()]
    w = p.pivot_table(index="bbl", columns="year", values=["I_p1", "I_p2", "gfa", "site_eui", "wn_site_eui"], aggfunc="first")
    meta = p[p.year == 2017].set_index("bbl")[["ptype", "limit_type", "L_p1", "L_p2"]]
    df = pd.DataFrame(index=w.index)
    for v in ["I_p1", "I_p2", "gfa", "site_eui", "wn_site_eui"]:
        for y in Y:
            df[f"{v}_{y}"] = w[(v, y)]
    df = df.join(meta)
    if min_gfa:
        df = df[df.gfa_2017 > min_gfa]
    vc = df.ptype.value_counts()
    df["grp"] = df.ptype.where(df.ptype.map(vc) >= 30, "Khác")
    return df


def core(df, per, ql=0.025, qh=0.975, detrend=True, tables=False):
    I = {y: df[f"I_{per}_{y}"].to_numpy() for y in Y}
    L = df[f"L_{per}"].to_numpy(); G = df["gfa_2017"].to_numpy(); grp = df["grp"].to_numpy()
    codes, uniq = pd.factorize(grp)
    def med_by(x):
        m = np.ones(len(uniq))
        if detrend:
            for k in range(len(uniq)):
                m[k] = np.median(x[codes == k])
        return m[codes]
    ra, rb = I[2016] / I[2015], I[2017] / I[2016]
    m1, m2 = med_by(ra), med_by(rb)
    da, db = ra / m1, rb / m2
    r2 = ((I[2016] + I[2017]) / 2) / ((I[2015] + I[2016]) / 2); d2 = r2 / med_by(r2)
    qlo, qhi, qlo2, qhi2 = (np.empty(len(uniq)) for _ in range(4))
    for k in range(len(uniq)):
        s = codes == k
        pooled = np.concatenate([da[s], db[s]])
        qlo[k], qhi[k] = np.quantile(pooled, [ql, qh]); qlo2[k], qhi2[k] = np.quantile(d2[s], [ql, qh])
    def zone_pen(Ix, lo, hi):
        z = (Ix >= L / hi[codes]) & (Ix <= L / lo[codes])
        P = PEN * np.maximum(0, Ix - L) * G
        return z, P
    z1, P1 = zone_pen(I[2017], qlo, qhi)
    Ibar = (I[2016] + I[2017]) / 2
    z2, P2 = zone_pen(Ibar, qlo2, qhi2)
    out = {"bldg_1y": z1.mean(), "pen_1y": P1[z1].sum() / P1.sum() if P1.sum() > 0 else np.nan,
           "bldg_2y": z2.mean(), "pen_2y": P2[z2].sum() / P2.sum() if P2.sum() > 0 else np.nan}
    if not tables:
        return out
    # bảng chi tiết
    Id = np.vstack([I[2015], I[2016] / m1, I[2017] / (m1 * m2)])
    cv = Id.std(axis=0, ddof=1) / Id.mean(axis=0)
    rq, ind = [], []
    for k, name in list(enumerate(uniq)) + [(-1, "TOÀN TẬP")]:
        s = codes == k if k >= 0 else np.ones(len(codes), bool)
        pooled = np.concatenate([da[s], db[s]]); raw = np.concatenate([ra[s], rb[s]])
        mad = 1.4826 * np.median(np.abs(pooled - np.median(pooled))) / np.median(pooled)
        mad2 = 1.4826 * np.median(np.abs(d2[s] - np.median(d2[s]))) / np.median(d2[s])
        lo, hi = (qlo[k], qhi[k]) if k >= 0 else np.quantile(pooled, [ql, qh])
        lo2, hi2 = (qlo2[k], qhi2[k]) if k >= 0 else np.quantile(d2[s], [ql, qh])
        rq.append({"period": per, "type": name, "n_bldg": int(s.sum()), "median_r_raw": np.median(raw), "q_lo": lo, "q_hi": hi,
                   "cv_within_median": np.median(cv[s]), "robust_sd_MAD": mad, "median_r2_raw": np.median(r2[s]), "q_lo2": lo2, "q_hi2": hi2, "robust_sd_MAD_2y": mad2})
        for ver, z, P in (("1y_CY2017", z1, P1), ("2y_mean2016_17", z2, P2)):
            ind.append({"period": per, "version": ver, "type": name, "n_bldg": int(s.sum()), "pct_bldg_zone": 100 * z[s].mean(),
                        "pct_penalty_zone": 100 * P[s & z].sum() / P[s].sum() if P[s].sum() > 0 else np.nan,
                        "total_penalty_usd": P[s].sum(), "n_over_limit": int((P[s] > 0).sum())})
    flips = []
    for (a, b) in ((2015, 2016), (2016, 2017)):
        fa, fb = I[a] > L, I[b] > L
        flips.append({"period": per, "pair": f"{a}->{b}", "n": len(L), "pct_over_a": 100 * fa.mean(), "pct_over_b": 100 * fb.mean(),
                      "pct_flip": 100 * (fa != fb).mean(), "n_pass_to_fail": int((~fa & fb).sum()), "n_fail_to_pass": int((fa & ~fb).sum())})
    return out, pd.DataFrame(rq), pd.DataFrame(ind), pd.DataFrame(flips), dict(da=da, db=db, d2=d2, z1=z1, ratio_L=I[2017] / L, grp=grp, codes=codes, uniq=uniq, qlo=qlo, qhi=qhi)


def boot(df, per, n, **kw):
    rng = np.random.default_rng(SEED)
    res = []
    for _ in range(n):
        idx = rng.integers(0, len(df), len(df))
        res.append(core(df.iloc[idx], per, **kw))
    return pd.DataFrame(res)


def kline(df, per, n=0, **kw):
    pt = core(df, per, **kw)
    row = {f"{k}": 100 * v for k, v in pt.items()}
    if n:
        b = boot(df, per, n, **kw)
        for k in pt:
            row[f"{k}_lo"], row[f"{k}_hi"] = 100 * np.nanquantile(b[k], [0.025, 0.975])
    return row


def main(nboot, check):
    df = wide()
    print("n analysis:", len(df), "| groups:", df.grp.value_counts().to_dict())
    km = []
    for per in ("p1", "p2"):
        r = kline(df, per, nboot); r["period"] = per; km.append(r)
    km = pd.DataFrame(km)
    print(km.round(2).to_string())
    if check:
        return km
    km.to_csv(S0 / "k_metrics_bootstrap.csv", index=False)
    RQ, IND, FL = [], [], []
    extras = {}
    for per in ("p1", "p2"):
        _, rq, ind, fl, ex = core(df, per, tables=True); RQ.append(rq); IND.append(ind); FL.append(fl); extras[per] = ex
    pd.concat(RQ).to_csv(S0 / "ratio_quantiles_by_type.csv", index=False)
    pd.concat(IND).to_csv(S0 / "indeterminate_share.csv", index=False)
    pd.concat(FL).to_csv(S0 / "status_flips.csv", index=False)
    # độ nhạy (ước lượng điểm, % ; cả hai kỳ)
    sens = []
    def add(name, d, **kw):
        for per in ("p1", "p2"):
            r = kline(d, per, 0, **kw); r.update(variant=name, period=per, n=len(d)); sens.append(r)
    add("chinh (GFA 5 %, bỏ xu hướng, p2.5–97.5)", df)
    for t, nm in (("_gfa02", "GFA ≤ 2 %"), ("_gfa10", "GFA ≤ 10 %"), ("_dedupident", "gộp dòng trùng giống hệt (CY2017)")):
        p = ROOT / "_data" / "N09" / f"panel_2014_2017{t}.parquet"
        if p.exists():
            add(nm, wide(t))
    add("không bỏ xu hướng chung", df, detrend=False)
    add("phân vị 5–95 %", df, ql=0.05, qh=0.95)
    add("chỉ toà > 50.000 ft² (GFA 2017)", wide(min_gfa=50000))
    add("chỉ Multifamily Housing", df[df.ptype == "Multifamily Housing"])
    add("bỏ Multifamily (cận dưới khi chưa tách Art. 321)", df[df.ptype != "Multifamily Housing"])
    pd.DataFrame(sens).to_csv(S0 / "sensitivity.csv", index=False)
    # phân tích phụ
    aux = []
    for name, d in (("toàn panel", df), ("Multifamily Housing", df[df.ptype == "Multifamily Housing"]), ("không phải Multifamily", df[df.ptype != "Multifamily Housing"])):
        x = d.I_p1_2017 / d.L_p1
        over = x > 1
        aux.append({"subset": name, "n": len(d), "pct_over_2024_29_CY2017": 100 * over.mean(), "n_over": int(over.sum()),
                    "pct_of_over_by_lt10pct": 100 * (over & (x < 1.10)).sum() / max(over.sum(), 1),
                    "pct_over_2030_34_CY2017": 100 * (d.I_p2_2017 > d.L_p2).mean()})
    aux.append({"subset": "LL97 yr1 CY2024 Art.320 (R4 tr.5)", "n": 10437, "pct_over_2024_29_CY2017": 100 * 470 / 10437, "n_over": 470,
                "pct_of_over_by_lt10pct": 100 * 149 / 470})
    pd.DataFrame(aux).to_csv(S0 / "aux_compare.csv", index=False)
    # quy mô theo diện tích trong file gốc (25–50k) và trong panel
    long = pd.read_parquet(ROOT / "_data" / "N09" / "panel_2014_2017.parquet")
    sz = long.groupby("year").apply(lambda g: pd.Series({"rows": len(g), "n_25k_50k": int(((g.gfa > 25000) & (g.gfa <= 50000)).sum()), "n_le_25k": int((g.gfa <= 25000).sum())}), include_groups=False)
    sz.loc["panel(2017 GFA)"] = [len(df), int(((df.gfa_2017 > 25000) & (df.gfa_2017 <= 50000)).sum()), int((df.gfa_2017 <= 25000).sum())]
    sz.to_csv(S0 / "size_counts.csv")
    # thời tiết: phân vị tỉ số năm kề (bỏ xu hướng toàn tập) của Site EUI vs Weather-Normalized Site EUI
    wn = []
    for v in ("site_eui", "wn_site_eui"):
        a = (df[f"{v}_2016"] / df[f"{v}_2015"]); b = (df[f"{v}_2017"] / df[f"{v}_2016"])
        r = pd.concat([a / a.median(), b / b.median()]).replace([np.inf, -np.inf], np.nan).dropna()
        r = r[r > 0]
        wn.append({"metric": v, "n_ratios": len(r), "q_lo": r.quantile(0.025), "q_hi": r.quantile(0.975), "robust_sd_MAD": 1.4826 * (r - r.median()).abs().median()})
    pd.DataFrame(wn).to_csv(S0 / "aux_weather_normalized.csv", index=False)
    figs(df, extras, pd.concat(IND))
    print(pd.concat(IND).query("type=='TOÀN TẬP'").round(3).to_string())
    print(pd.concat(FL).round(2).to_string()); print(pd.DataFrame(aux).round(2).to_string()); print(sz); print(pd.DataFrame(wn).round(4))
    return km


def figs(df, ex, ind):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    e = ex["p1"]
    # (1) phân bố r theo nhóm
    fig, ax = plt.subplots(figsize=(8, 4.5)); data, labs = [], []
    for k, nm in enumerate(e["uniq"]):
        s = e["codes"] == k; data.append(np.log(np.concatenate([e["da"][s], e["db"][s]]))); labs.append(f"{nm} (n={s.sum()})")
    ax.boxplot(data, vert=False, whis=(2.5, 97.5), showfliers=False); ax.set_yticks(range(1, len(labs) + 1), labs, fontsize=7)
    ax.set_xlabel("log r (tỉ số năm kề, đã bỏ xu hướng; râu = p2,5–97,5)"); ax.set_title("Hình 1 — Dao động năm kề của I (kỳ 2024–29), CY2015–17")
    fig.tight_layout(); fig.savefig(S0 / "fig1_ratio_by_type.png", dpi=150); plt.close(fig)
    pd.DataFrame({"grp": np.concatenate([e["grp"], e["grp"]]), "r_detr": np.concatenate([e["da"], e["db"]])}).to_csv(S0 / "fig1_data.csv", index=False)
    # (2) I_2017/L với dải vùng (toàn tập: trung vị các nhóm)
    fig, ax = plt.subplots(figsize=(8, 4)); x = e["ratio_L"]
    ax.hist(np.clip(x, 0, 3), bins=120, color="#4a6fa5"); lo, hi = 1 / np.median(e["qhi"]), 1 / np.median(e["qlo"])
    ax.axvspan(lo, hi, color="orange", alpha=0.3, label=f"vùng không phân định (trung vị nhóm) [{lo:.2f}, {hi:.2f}]"); ax.axvline(1, color="k")
    ax.set_xlabel("I_2017 / L (kỳ 2024–29; cắt ở 3)"); ax.set_ylabel("số toà"); ax.legend(fontsize=8); ax.set_title("Hình 2 — Vị trí toà so với giới hạn")
    fig.tight_layout(); fig.savefig(S0 / "fig2_I_over_L.png", dpi=150); plt.close(fig)
    pd.DataFrame({"I_over_L_p1": x, "in_zone": e["z1"]}).to_csv(S0 / "fig2_data.csv", index=False)
    # (3) % tiền phạt không phân định 1 năm vs 2 năm
    t = ind[ind.type == "TOÀN TẬP"].pivot(index="period", columns="version", values="pct_penalty_zone")
    t.to_csv(S0 / "fig3_data.csv")
    ax = t.rename(index={"p1": "2024–29", "p2": "2030–34"}).plot.bar(figsize=(6, 4), rot=0)
    ax.set_ylabel("% tiền phạt trong vùng không phân định"); ax.axhline(5, ls="--", c="r", lw=0.8); ax.axhline(2, ls=":", c="r", lw=0.8)
    ax.set_title("Hình 3 — 1 năm (CY2017) vs trung bình 2016–17"); plt.tight_layout(); plt.savefig(S0 / "fig3_penalty_share.png", dpi=150); plt.close()


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--nboot", type=int, default=2000); a.add_argument("--check", action="store_true")
    o = a.parse_args(); main(o.nboot, o.check)
