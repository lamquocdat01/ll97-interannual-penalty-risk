"""N09 P0 Việc 3 — chẩn đoán đuôi trên panel S0 (THĂM DÒ, tập đã nhìn). Quy tắc: P0/PILOT_NOTE_N09.md (ghi trước khi đếm).
Ra P0/: tail_cases.csv, tail_summary.csv, variance_by_fuel.csv, pilot_two_layer.csv, pilot_margin.csv, figs/*.png + csv.
Dùng: python p0_pilot.py [--nboot 2000] [--check]"""
import argparse, hashlib
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(r"D:\NEW60"); P0 = ROOT / "02 Working" / "N09_LL97-compliance-interannual-uncertainty" / "P0"; FIG = P0 / "figs"
SEED = 20261203; PEN = 268.0; Y = [2015, 2016, 2017]
COEF = {"p1": dict(elec=0.000288962, gas=0.00005311, oil2=0.00007421, oil4=0.00007529, steam=0.00004493, diesel=0.00007421, oil1=0.00007350, propane=0.00006425),
        "p2": dict(elec=0.000145, gas=0.00005311, oil2=0.00007421, oil4=0.00007529, steam=0.0000432, diesel=0.00007421, oil1=0.00007350, propane=0.00006425)}
GROUP = {"elec": "điện", "gas": "gas", "steam": "steam", "oil1": "dầu", "oil2": "dầu", "oil4": "dầu", "diesel": "dầu", "propane": "dầu"}


def load():
    long = pd.read_parquet(ROOT / "_data" / "N09" / "panel_2014_2017.parquet")
    p = long[long.in_panel & long.L_p1.notna()].copy()
    for pr, c in COEF.items():
        for f, v in c.items():
            p[f"E_{pr}_{f}"] = p[f] * v
    vals = ["I_p1", "I_p2", "gfa"] + list(COEF["p1"]) + [f"E_{pr}_{f}" for pr in COEF for f in COEF[pr]] + ["E_p1", "E_p2"]
    w = p.pivot_table(index="bbl", columns="year", values=vals, aggfunc="first")
    df = pd.DataFrame({f"{v}_{y}": w[(v, y)] for v in vals for y in Y})
    df = df.join(p[p.year == 2017].set_index("bbl")[["ptype", "L_p1", "L_p2"]])
    vc = df.ptype.value_counts(); df["grp"] = df.ptype.where(df.ptype.map(vc) >= 30, "Khác")
    return df


def raw_dup_flags(bbls):
    rp = ROOT / "_data" / "N09" / "raw_parquet"; flag = pd.Series(False, index=bbls)
    for cy, bc in ((2015, "NYC Borough, Block and Lot (BBL)"), (2016, "BBL - 10 digits"), (2017, "BBL - 10 digits")):
        d = pd.read_parquet(rp / f"CY{cy}.parquet"); b = d[bc].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
        flag |= pd.Series(bbls, index=bbls).isin(set(b[b.duplicated(keep=False)]))
        if "Property Id" in d:
            pid = d["Property Id"].astype(str); dupb = set(b[pid.duplicated(keep=False)])
            flag |= pd.Series(bbls, index=bbls).isin(dupb)
    return flag


def classify(df):
    codes, uniq = pd.factorize(df.grp)
    la = np.log(df.I_p1_2016 / df.I_p1_2015).to_numpy(); lb = np.log(df.I_p1_2017 / df.I_p1_2016).to_numpy()
    da, db, sig = la.copy(), lb.copy(), np.empty(len(uniq))
    for k in range(len(uniq)):
        m = codes == k; da[m] -= np.median(la[m]); db[m] -= np.median(lb[m])
        x = np.concatenate([da[m], db[m]]); sig[k] = 1.4826 * np.median(np.abs(x - np.median(x)))
    h = 1.96 * sig[codes]; ea, eb = np.abs(da) > h, np.abs(db) > h
    I15, I16, I17 = df.I_p1_2015.to_numpy(), df.I_p1_2016.to_numpy(), df.I_p1_2017.to_numpy()
    fe = raw_dup_flags(df.index.to_numpy()).to_numpy()
    fuels = list(COEF["p1"]); fc = np.zeros(len(df), bool)
    for f in fuels:
        pres = np.vstack([df[f"{f}_{y}"].to_numpy() > 0 for y in Y]); fc |= pres.any(0) & ~pres.all(0)
    g = np.vstack([df[f"gfa_{y}"].to_numpy() for y in Y]); fd = g.max(0) / g.min(0) - 1 > 0.02
    fa = ea & (np.abs(I17 / I15 - 1) <= 0.10); fb = ea & (np.abs(I17 / I16 - 1) <= 0.10) & ~fa
    ext = ea | eb
    cls = np.where(~ext, "", np.where(fe, "e", np.where(fc, "c", np.where(fd, "d", np.where(fa, "a", np.where(fb, "b", "f"))))))
    out = pd.DataFrame({"bbl": df.index, "grp": df.grp.to_numpy(), "ptype": df.ptype.to_numpy(), "extreme_pair_a": ea, "extreme_pair_b": eb,
                        "logr_a_detr": da, "logr_b_detr": db, "band_1p96sigma": h, "flag_e": fe, "flag_c": fc, "flag_d": fd, "flag_a": fa, "flag_b": fb, "class": cls},
                       index=df.index)
    return out


def zone_metrics(d, per, mode):
    I = {y: d[f"I_{per}_{y}"].to_numpy() for y in Y}; L = d[f"L_{per}"].to_numpy(); G = d.gfa_2017.to_numpy()
    codes, uniq = pd.factorize(d.grp.to_numpy()); out = {}
    for ver in ("1y", "2y"):
        if ver == "1y":
            parts = [I[2016] / I[2015], I[2017] / I[2016]]; Ix = I[2017]
        else:
            parts = [((I[2016] + I[2017]) / 2) / ((I[2015] + I[2016]) / 2)]; Ix = (I[2016] + I[2017]) / 2
        lo, hi = np.empty(len(uniq)), np.empty(len(uniq))
        for k in range(len(uniq)):
            m = codes == k
            x = np.concatenate([p[m] / np.median(p[m]) for p in parts])
            if mode == "robust":
                lx = np.log(x); s = 1.4826 * np.median(np.abs(lx - np.median(lx))); lo[k], hi[k] = np.exp(-1.96 * s), np.exp(1.96 * s)
            else:
                lo[k], hi[k] = np.quantile(x, [0.025, 0.975])
        z = (Ix >= L / hi[codes]) & (Ix <= L / lo[codes]); P = PEN * np.maximum(0, Ix - L) * G
        out[f"bldg_{ver}"] = 100 * z.mean(); out[f"pen_{ver}"] = 100 * P[z].sum() / P.sum() if P.sum() > 0 else np.nan
    return out


def margin(d, per):
    I = {y: d[f"I_{per}_{y}"].to_numpy() for y in Y}
    r = np.concatenate([I[2016] / I[2015] / np.median(I[2016] / I[2015]), I[2017] / I[2016] / np.median(I[2017] / I[2016])])
    r2 = ((I[2016] + I[2017]) / (I[2015] + I[2016])); r2 = r2 / np.median(r2)
    return {"t_star_1y": 1 / np.quantile(r, 0.90), "t_star_2y": 1 / np.quantile(r2, 0.90)}


def boot(fn, d, n, rng):
    pt = fn(d); B = pd.DataFrame([fn(d.iloc[rng.integers(0, len(d), len(d))]) for _ in range(n)])
    row = dict(pt)
    for k in pt:
        row[k + "_lo"], row[k + "_hi"] = np.nanquantile(B[k], [0.025, 0.975])
    return row


def var_by_fuel(df, sub):
    rows = []
    d0 = df.loc[sub]
    for gname, d in [("TOÀN TẬP", d0)] + [(g, d0[d0.grp == g]) for g in sorted(d0.grp.unique())]:
        X = {k: [] for k in set(GROUP.values())}; T = []
        for a, b in ((2015, 2016), (2016, 2017)):
            Et = d[f"E_p1_{a}"].to_numpy()
            for k in X:
                X[k].append(sum((d[f"E_p1_{f}_{b}"] - d[f"E_p1_{f}_{a}"]).to_numpy() for f in GROUP if GROUP[f] == k) / Et)
        X = {k: np.concatenate(v) for k, v in X.items()}; T = sum(X.values()); vt = np.var(T)
        rows.append({"group": gname, "n_bldg": len(d), "n_pairs": len(T), "sd_rel_change": np.sqrt(vt), **{f"share_{k}": np.cov(X[k], T)[0, 1] / vt for k in sorted(X)}})
    return pd.DataFrame(rows)


def main(nboot, check):
    df = load(); assert len(df) == 4398, len(df)
    tc = classify(df)
    core = ~tc["class"].isin(["a", "c", "e"])
    res = []
    for per in ("p1", "p2"):
        for layer, d, mode in (("toàn phân phối", df, "emp"), ("lớp lõi (bỏ a,c,e)", df[core.to_numpy()], "emp"), ("dải bền ±1,96σ", df, "robust")):
            rng = np.random.default_rng(SEED)
            r = boot(lambda x: zone_metrics(x, per, mode), d, nboot, rng); r.update(period=per, layer=layer, n=len(d)); res.append(r)
    two = pd.DataFrame(res)
    mg = []
    for per in ("p1", "p2"):
        for layer, d in (("toàn phân phối", df), ("lớp lõi (bỏ a,c,e)", df[core.to_numpy()])):
            for t in ("Multifamily Housing", "Office"):
                dd = d[d.ptype == t]
                if len(dd) < 200:
                    continue
                rng = np.random.default_rng(SEED); r = boot(lambda x: margin(x, per), dd, nboot, rng); r.update(period=per, layer=layer, ptype=t, n=len(dd)); mg.append(r)
    mg = pd.DataFrame(mg)
    print(two.round(2).to_string()); print(mg.round(3).to_string())
    if check:
        return two, mg
    t = tc[tc["class"] != ""].copy()
    t["bbl_hash"] = [hashlib.sha256(b.encode()).hexdigest()[:12] for b in t.bbl]
    t.drop(columns=["bbl"]).to_csv(P0 / "tail_cases.csv", index=False)
    summ = []
    for g, d in [("TOÀN TẬP", tc)] + [(x, tc[tc.grp == x]) for x in sorted(tc.grp.unique())]:
        e = d[d["class"] != ""]
        row = {"group": g, "n_bldg": len(d), "n_extreme": len(e), "pct_extreme": 100 * len(e) / len(d)}
        for c in "abcdef":
            row[f"n_{c}"] = int((e["class"] == c).sum()); row[f"pct_{c}_of_extreme"] = 100 * (e["class"] == c).mean() if len(e) else np.nan
        for c in "abcde":
            row[f"anyflag_{c}_of_extreme"] = 100 * e[f"flag_{c}"].mean() if len(e) else np.nan
        summ.append(row)
    summ = pd.DataFrame(summ); summ.to_csv(P0 / "tail_summary.csv", index=False)
    vb = pd.concat([var_by_fuel(df, np.ones(len(df), bool)).assign(layer="toàn phân phối"), var_by_fuel(df, core.to_numpy()).assign(layer="lớp lõi (bỏ a,c,e)")])
    vb.to_csv(P0 / "variance_by_fuel.csv", index=False)
    two.to_csv(P0 / "pilot_two_layer.csv", index=False); mg.to_csv(P0 / "pilot_margin.csv", index=False)
    print(summ.round(1).to_string()); print(vb.round(3).to_string())
    figs(tc, two)


def figs(tc, two):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    FIG.mkdir(exist_ok=True)
    x = pd.DataFrame({"logr": np.concatenate([tc.logr_a_detr, tc.logr_b_detr]), "band": np.concatenate([tc.band_1p96sigma] * 2)})
    x["is_tail"] = x.logr.abs() > x.band; x.to_csv(FIG / "fig_p0_logr_core_tail.csv", index=False)
    fig, ax = plt.subplots(figsize=(7, 4)); bins = np.linspace(-1.2, 1.2, 121)
    ax.hist(x.logr[~x.is_tail].clip(-1.2, 1.2), bins=bins, color="#4a6fa5", label=f"lõi (|log r| ≤ 1,96σ), n={(~x.is_tail).sum()}")
    ax.hist(x.logr[x.is_tail].clip(-1.2, 1.2), bins=bins, color="#d9822b", label=f"đuôi, n={x.is_tail.sum()}")
    ax.set_yscale("log"); ax.set_xlabel("log tỉ số năm kề đã bỏ xu hướng (kỳ 2024–29; cắt ±1,2)"); ax.set_ylabel("số cặp (log)"); ax.legend(fontsize=8)
    ax.set_title("THĂM DÒ (tập đã nhìn CY2015–17): lõi và đuôi"); fig.tight_layout(); fig.savefig(FIG / "fig_p0_logr_core_tail.png", dpi=150); plt.close(fig)
    t = two.pivot_table(index=["period", "layer"], values=["pen_1y", "pen_2y"]).reset_index(); t.to_csv(FIG / "fig_p0_penalty_layers.csv", index=False)
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    for ax, per, nm in zip(axs, ("p1", "p2"), ("2024–29", "2030–34")):
        s = t[t.period == per].set_index("layer")[["pen_1y", "pen_2y"]]; s.plot.bar(ax=ax, rot=15, legend=(per == "p1"))
        ax.axhline(5, ls="--", c="r", lw=0.8); ax.set_title(nm); ax.set_xlabel("")
    axs[0].set_ylabel("% tiền phạt trong vùng không phân định"); fig.suptitle("THĂM DÒ: ba lớp, 1 năm vs trung bình 2 năm", fontsize=10)
    fig.tight_layout(); fig.savefig(FIG / "fig_p0_penalty_layers.png", dpi=150); plt.close(fig)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--nboot", type=int, default=2000); a.add_argument("--check", action="store_true")
    o = a.parse_args(); main(o.nboot, o.check)
