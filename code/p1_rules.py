"""N09 P1 Việc 6 — biên an toàn t* (mô hình M0) và so sánh luật trên tập đã nhìn (THĂM DÒ). Ra P1/rules_seen.csv.
Phần A — t*: P(vượt năm sau) ≤ α (5/10/20 %) cho toà đang ở I = t·L; r là tỉ số đã bỏ xu hướng (M0, theo nhóm loại toà, gộp 2 cặp);
  có cú sốc chung: r·c, c = exp(β·Δlog HDD) với 29 hiệu năm kề 1996–2025 (luật 2 năm: hiệu của trung bình trượt 2 năm),
  β = co giãn theo cặp năm (common_shock.csv) và β = 1,0 (độ nhạy cao, cỡ ESPM multifamily).
Phần B — luật (đánh giá chuyển 2016 → 2017, dữ liệu thô): 1 năm (hiện hành); dung sai 5 % / 10 % (không phạt nếu I ≤ (1+τ)L, phạt phần vượt (1+τ)L);
  trung bình 2 năm. Mỗi luật: D1 (% đổi trạng thái giữa hai lần xét), D3 quan sát (% tiền phạt 2017 của toà đạt ở lần xét 2016),
  tổng tiền phạt 2017 so luật hiện hành. Dùng: python p1_rules.py [--nboot 2000] [--check]"""
import argparse
import numpy as np, pandas as pd
import p1_common as c

ALPHA = (5, 10, 20); GRPS = ("Multifamily Housing", "Office", "TẤT CẢ")
BETA = {("p1", "Multifamily Housing"): 0.538, ("p1", "Office"): 0.875, ("p1", "TẤT CẢ"): 0.608,
        ("p2", "Multifamily Housing"): 0.698, ("p2", "Office"): 1.149, ("p2", "TẤT CẢ"): 0.777}   # common_shock.csv (làm tròn 3 số)


def hdd_diffs():
    W = pd.read_csv(c.ROOT / "_data" / "N09" / "weather" / "GSOM_USW00094728.csv", usecols=["DATE", "HTDD"]); W["yr"] = W.DATE.str[:4].astype(int)
    H = W.groupby("yr").HTDD.agg(["sum", "count"]); H = H[H["count"] == 12].loc[1995:2025, "sum"]
    d1 = np.diff(np.log(H.loc[1996:2025].to_numpy())); m2 = (H.to_numpy()[1:] + H.to_numpy()[:-1]) / 2; d2 = np.diff(np.log(m2))
    return d1, d2


D1H, D2H = hdd_diffs()


def tstar(D, per):
    out = {}
    la, _ = c.detr(D, per, 2015, 2016); lb, _ = c.detr(D, per, 2016, 2017)
    I = {y: D[f"I_{per}_{y}"].to_numpy() for y in c.Y}
    l2 = np.log((I[2016] + I[2017]) / (I[2015] + I[2016])); l2 = l2 - pd.Series(l2).groupby(D.grp.to_numpy()).transform("median").to_numpy()
    for gname in GRPS:
        m = np.ones(len(D), bool) if gname == "TẤT CẢ" else D.grp.eq(gname).to_numpy()
        r1 = np.concatenate([la[m], lb[m]]); r2 = l2[m]
        for rule, r, dh in (("1 năm", r1, D1H), ("TB 2 năm", r2, D2H)):
            for shock, beta in (("không", 0.0), ("β theo cặp năm", BETA[(per, gname)]), ("β = 1,0", 1.0)):
                tot = (r[:, None] + beta * dh[None, :]).ravel() if beta else r
                for a in ALPHA:
                    out[f"{gname}|{rule}|{shock}|{a}"] = float(np.exp(-np.quantile(tot, 1 - a / 100)))
    return out


def rules(D, per):
    A = D[f"in_{per}"].to_numpy(); L = D[f"L_mix_{per}"].to_numpy()[A]; G = D.gfa_2017.to_numpy()[A]
    I = {y: D[f"I_{per}_{y}"].to_numpy()[A] for y in c.Y}; out = {}
    def pen(V, T): return c.PEN * np.maximum(0, V - T) * G
    base = pen(I[2017], L).sum()
    for nm, (V16, V17, T) in {"1 năm (hiện hành)": (I[2016], I[2017], L), "dung sai 5 %": (I[2016], I[2017], 1.05 * L),
                              "dung sai 10 %": (I[2016], I[2017], 1.10 * L), "TB 2 năm": ((I[2015] + I[2016]) / 2, (I[2016] + I[2017]) / 2, L)}.items():
        s16, s17 = V16 > T, V17 > T; P17 = pen(V17, T)
        out[f"{nm}|D1 % đổi trạng thái 2016→2017"] = 100 * (s16 != s17).mean()
        out[f"{nm}|D3 quan sát % tiền phạt bất ngờ"] = 100 * P17[~s16].sum() / P17.sum() if P17.sum() > 0 else np.nan
        out[f"{nm}|tổng tiền phạt 2017 / luật hiện hành"] = P17.sum() / base
        out[f"{nm}|% toà vượt 2017"] = 100 * s17.mean()
    return out


def run(nboot, check=False):
    D = c.build(); rows = []
    for per in c.PER:
        for ln, f in list(c.LAYERS.items())[:2]:
            Dl = D[f(D)]
            r = c.boot_rows(lambda x: tstar(x, per), Dl, nboot)
            for k in [k for k in r if not k.endswith(("_lo", "_hi"))]:
                g, rule, shock, a = k.split("|")
                rows.append({"part": "A t*", "period": c.PERNAME[per], "layer": ln, "group": g, "rule": rule, "common_shock": shock, "alpha_pct": int(a),
                             "metric": "t* = I/L", "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": len(Dl) if g == "TẤT CẢ" else int(Dl.grp.eq(g).sum())})
            r = c.boot_rows(lambda x: rules(x, per), Dl, nboot)
            for k in [k for k in r if not k.endswith(("_lo", "_hi"))]:
                rule, met = k.split("|")
                rows.append({"part": "B luật", "period": c.PERNAME[per], "layer": ln, "group": "tập tiền phạt", "rule": rule, "common_shock": "có (dữ liệu thô)",
                             "alpha_pct": None, "metric": met, "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": int(Dl[f"in_{per}"].sum())})
    R = pd.DataFrame(rows)
    if not check:
        with open(c.P1 / "rules_seen.csv", "w", encoding="utf-8", newline="") as fh:
            fh.write(f"# {c.HEAD}\n"); R.to_csv(fh, index=False)
    return R


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--nboot", type=int, default=c.NBOOT); a.add_argument("--check", action="store_true"); o = a.parse_args()
    R = run(o.nboot, o.check); pd.set_option("display.width", 250)
    print(R[(R.part == "B luật") | ((R.alpha_pct == 10) & (R.group != "TẤT CẢ"))].round(3).to_string(max_colwidth=40))
