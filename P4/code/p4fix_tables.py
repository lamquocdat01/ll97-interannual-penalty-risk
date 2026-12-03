"""N09 P4fix — bày lại kết quả ĐÃ CÓ theo đúng mã và định nghĩa cũ (p1_common.build, p2_common.obs_metrics/transitions, p1_common.boot_rows,
2.000 bootstrap theo toà, seed 20261203). Không định nghĩa đại lượng mới. Nhãn: exploratory (LL84 CY2015–17).
(a) D1, P(vượt|đạt), P(đạt|vượt), D3obs theo TỪNG cặp năm (R2 S3, S4).
(b) S8: phần của TỔNG tiền phạt bất ngờ, của tổng tiền phạt và của số toà theo tứ phân vị GFA (mốc của P2/seen_reference.csv).
(c) Kiểm chênh Q1 14,3 % (seen_reference, 459 toà) so với 18,6 % (script khoá, 448 toà > 50.000 ft²).
Ra P4/tables_fix/*.csv. Chạy: python P4/code/p4fix_tables.py"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
P4 = Path(__file__).resolve().parents[1]; TOP = P4.parent; sys.path.insert(0, str(TOP / "code"))
import p1_common as c, p2_common as q
OUT = P4 / "tables_fix"; OUT.mkdir(exist_ok=True)
PAIRS = ((2015, 2016), (2016, 2017))

D = c.build()
rows = []
for per in c.PER:
    A = D[D[f"in_{per}"]]
    for ln, f in list(c.LAYERS.items())[:2]:
        X = A[f(A)]
        for a, b in PAIRS:
            fn = lambda d, a=a, b=b: {k: v for k, v in q.obs_metrics([(d[f"I_{per}_{a}"].to_numpy(), d[f"I_{per}_{b}"].to_numpy(), d[f"L_mix_{per}"].to_numpy(), d.gfa_2017.to_numpy())]).items() if k in ("D1", "P_vuot_khi_dat", "H6_P_dat_khi_vuot", "D3obs")}
            r = c.boot_rows(fn, X, c.NBOOT)
            for k in ("D1", "P_vuot_khi_dat", "H6_P_dat_khi_vuot", "D3obs"):
                rows.append({"period": c.PERNAME[per], "layer": ln, "pair": f"{a}→{b}", "metric": k, "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": len(X)})
pd.DataFrame(rows).to_csv(OUT / "by_pair.csv", index=False, encoding="utf-8")

# (b) S8 — mốc tứ phân vị như p2_seen_ref (panel 4.398 toà, GFA 2017)
cuts = np.quantile(D.gfa_2017, [0.25, 0.5, 0.75]); per = "p1"
Cc = D[D[f"in_{per}"] & D.core.to_numpy()]

def shares(d):
    qq = np.digitize(d.gfa_2017.to_numpy(), cuts); L = d[f"L_mix_{per}"].to_numpy(); G = d.gfa_2017.to_numpy()
    S = np.zeros(4); T = np.zeros(4)
    for a, b in PAIRS:
        sa, sb, Pb = q.transitions(d[f"I_{per}_{a}"].to_numpy(), d[f"I_{per}_{b}"].to_numpy(), L, G)
        for j in range(4):
            m = qq == j; S[j] += Pb[m & ~sa].sum(); T[j] += Pb[m].sum()
    o = {}
    for j in range(4):
        o[f"Q{j+1}|share_of_surprise_penalty"] = 100 * S[j] / S.sum(); o[f"Q{j+1}|share_of_all_penalty"] = 100 * T[j] / T.sum()
        o[f"Q{j+1}|share_of_buildings"] = 100 * (qq == j).mean(); o[f"Q{j+1}|D3obs_within_quartile"] = 100 * S[j] / T[j] if T[j] > 0 else np.nan
    o["all|D3obs"] = 100 * S.sum() / T.sum(); return o

r = c.boot_rows(shares, Cc, c.NBOOT)
S8 = [{"quartile": k.split("|")[0], "quantity": k.split("|")[1], "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"]} for k in r if not k.endswith(("_lo", "_hi"))]
S8 = pd.DataFrame(S8); S8["n_bldg_total"] = len(Cc)
S8["gfa_range_ft2"] = S8.quartile.map({"Q1": f"< {cuts[0]:,.0f}", "Q2": f"{cuts[0]:,.0f}–{cuts[1]:,.0f}", "Q3": f"{cuts[1]:,.0f}–{cuts[2]:,.0f}", "Q4": f"≥ {cuts[2]:,.0f}", "all": ""})
S8.to_csv(OUT / "surprise_by_quartile.csv", index=False, encoding="utf-8")

# (c) chênh Q1
qq = np.digitize(Cc.gfa_2017, cuts); Q1 = Cc[qq == 0]
small = Q1[Q1.gfa_2017 <= 50000]
chk = [{"item": "Q1 core CP0 (seen_reference population)", "n": len(Q1)},
       {"item": "of which GFA 2017 ≤ 50,000 ft² (excluded by the locked script's main set)", "n": len(small)},
       {"item": "Q1 D3obs, all Q1 (point)", "n": shares(Q1.assign())["all|D3obs"] if len(Q1) else np.nan},
       {"item": "Q1 D3obs, Q1 with GFA > 50,000 ft² (point)", "n": shares(Q1[Q1.gfa_2017 > 50000])["all|D3obs"]}]
pd.DataFrame(chk).to_csv(OUT / "q1_check.csv", index=False, encoding="utf-8")
pd.set_option("display.width", 200)
print(pd.DataFrame(rows).round(2).to_string()); print(S8.round(2).to_string()); print(pd.DataFrame(chk))
