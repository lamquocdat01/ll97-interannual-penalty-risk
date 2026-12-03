"""N09 P2 Việc 1 (trước khi băm) — số tham chiếu trên tập ĐÃ NHÌN CY2015–17 cần ghi vào prereg:
mốc tứ phân vị GFA (panel 4.398 toà, GFA 2017), đường tần suất vượt năm sau theo I/L và t*_obs (CP0, kỳ 2024–29, thô, gộp 2 cặp),
D1 / D3obs / H6 theo tứ phân vị GFA. Ra P2/seen_reference.csv, P2/seen_freq_curve.csv. Dùng: python p2_seen_ref.py [--nboot 2000] [--check]"""
import argparse
import numpy as np, pandas as pd
import p1_common as c, p2_common as q

PAIRS = ((2015, 2016), (2016, 2017))


def curve_tstar(D, per="p1"):
    L = D[f"L_mix_{per}"].to_numpy(); x = np.concatenate([D[f"I_{per}_{a}"].to_numpy() / L for a, _ in PAIRS])
    y = np.concatenate([(D[f"I_{per}_{b}"].to_numpy() > L) for _, b in PAIRS]).astype(float)
    return q.freq_curve(x, y)


def by_quart(D, cuts, per="p1"):
    out = {}; G = D.gfa_2017.to_numpy(); qq = np.digitize(G, cuts)
    for j in range(4):
        m = qq == j; d = D[m]; L = d[f"L_mix_{per}"].to_numpy(); Gd = d.gfa_2017.to_numpy()
        r = q.obs_metrics([(d[f"I_{per}_{a}"].to_numpy(), d[f"I_{per}_{b}"].to_numpy(), L, Gd) for a, b in PAIRS])
        for k in ("D1", "P_vuot_khi_dat", "H6_P_dat_khi_vuot", "D3obs"):
            out[f"Q{j+1}|{k}"] = r[k]
    return out


def main(nboot, check):
    D = c.build(); cuts = np.quantile(D.gfa_2017, [0.25, 0.5, 0.75]); rows = []
    for k, v in zip(("GFA p25", "GFA p50", "GFA p75"), cuts):
        rows.append({"item": k, "subset": "panel 4.398 toà, GFA 2017 (ft²)", "value": v})
    for per in c.PER:
        A = D[D[f"in_{per}"]]
        for ln, f in list(c.LAYERS.items())[:2]:
            for gname, Dg in (("CP-tập tiền phạt", A[f(A)]), ("multifamily", A[f(A) & A.ptype.eq("Multifamily Housing").to_numpy()])):
                T, ts = curve_tstar(Dg, per)
                r = c.boot_rows(lambda x: {"t": curve_tstar(x, per)[1]}, Dg, nboot)
                rows.append({"item": "t*_obs (đường tần suất cắt 10 %)", "subset": f"{c.PERNAME[per]} | {ln} | {gname}", "value": r["t"], "lo": r["t_lo"], "hi": r["t_hi"], "n_bldg": len(Dg)})
                if not check:
                    T.assign(period=c.PERNAME[per], layer=ln, group=gname).to_csv(q.P2 / "seen_freq_curve.csv", mode="a" if (q.P2 / "seen_freq_curve.csv").exists() else "w",
                                                                              header=not (q.P2 / "seen_freq_curve.csv").exists(), index=False)
        Dl = A[A.core.to_numpy()]
        r = c.boot_rows(lambda x: by_quart(x, cuts, per), Dl, nboot)
        for k in [k for k in r if not k.endswith(("_lo", "_hi"))]:
            qn, met = k.split("|")
            rows.append({"item": met, "subset": f"{c.PERNAME[per]} | lớp lõi | tứ phân vị GFA {qn}", "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"],
                         "n_bldg": int((np.digitize(Dl.gfa_2017, cuts) == int(qn[1]) - 1).sum())})
    R = pd.DataFrame(rows)
    if not check:
        with open(q.P2 / "seen_reference.csv", "w", encoding="utf-8", newline="") as fh:
            fh.write(f"# {c.HEAD}\n"); R.to_csv(fh, index=False)
    pd.set_option("display.width", 220); print(R.round(4).to_string()); return R


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--nboot", type=int, default=c.NBOOT); a.add_argument("--check", action="store_true"); o = a.parse_args()
    if not o.check and (q.P2 / "seen_freq_curve.csv").exists():
        (q.P2 / "seen_freq_curve.csv").unlink()
    main(o.nboot, o.check)
