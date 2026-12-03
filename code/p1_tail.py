"""N09 P1 Việc 7 — quy tắc phân loại ca cực trị cho cửa sổ T ≥ 4 năm (P1/TAIL_RULES_N09.md), cài cho T bất kỳ;
chạy thử dạng rút gọn trên T = 3 (CY2015–17) chỉ để chắc mã chạy. Ra P1/tail_rules_dryrun.csv. THĂM DÒ."""
import numpy as np, pandas as pd
import p1_common as c

FUELS = ["elec", "gas", "steam", "oil1", "oil2", "oil4", "diesel", "propane"]
K_SIG = 1.96; RETURN_TOL = 0.10; GFA_TOL = 0.02


def classify_window(I, gfa, fuel_present, dup_flag, grp):
    """I: (n, T) cường độ; gfa: (n, T); fuel_present: (n, T, F) bool; dup_flag: (n,) bool; grp: (n,) nhóm loại toà.
    Trả DataFrame: cờ từng cặp cực trị, nhãn theo thứ tự ưu tiên e > c > d > a > b > f, và trạng thái 'chưa đủ năm'."""
    n, T = I.shape; lr = np.diff(np.log(I), axis=1)
    med = np.column_stack([pd.Series(lr[:, t]).groupby(grp).transform("median").to_numpy() for t in range(T - 1)]); x = lr - med
    s = {k: 1.4826 * np.median(np.abs(x[grp == k] - np.median(x[grp == k]))) for k in np.unique(grp)}
    sig = np.array([s[k] for k in grp]); ext = np.abs(x) > K_SIG * sig[:, None]
    lab = np.full(n, "", dtype=object)
    fc = (fuel_present.any(axis=1) & ~fuel_present.all(axis=1)).any(axis=1)
    fd = gfa.max(axis=1) / gfa.min(axis=1) - 1 > GFA_TOL
    fa = np.zeros(n, bool); fb = np.zeros(n, bool)
    for t in range(T - 1):                          # cặp t: năm t → t+1 cực trị
        e = ext[:, t]
        # (a) nhảy-rồi-về trong 1–2 năm: tồn tại s ∈ {t+2, t+3} với |I_s/I_t − 1| ≤ 10 %
        back = np.zeros(n, bool)
        for s_ in (t + 2, t + 3):
            if s_ < T:
                back |= np.abs(I[:, s_] / I[:, t] - 1) <= RETURN_TOL
        # (b) đổi bền ≥ 2 năm: I_{t+2} (và I_{t+3} nếu có) đều trong ±10 % của I_{t+1}
        keep = np.ones(n, bool); have = False
        for s_ in (t + 2, t + 3):
            if s_ < T:
                have = True; keep &= np.abs(I[:, s_] / I[:, t + 1] - 1) <= RETURN_TOL
        fa |= e & back; fb |= e & have & keep & ~back
    anyext = ext.any(axis=1)
    lab[anyext] = "f"
    for code, flag in (("b", fb), ("a", fa), ("d", fd), ("c", fc), ("e", dup_flag)):   # gán ngược để ưu tiên e cao nhất
        lab[anyext & flag] = code
    out = pd.DataFrame({"n_extreme_pairs": ext.sum(axis=1), "flag_a": fa, "flag_b": fb, "flag_c": fc, "flag_d": fd, "flag_e": dup_flag, "class": lab,
                        "only_last_pair_undecided": anyext & ext[:, -1] & ~ext[:, :-1].any(axis=1)})
    return out


if __name__ == "__main__":
    D = c.build(); per = "p1"
    I = np.column_stack([D[f"I_{per}_{y}"] for y in c.Y]); G = np.column_stack([D[f"gfa_{y}"] for y in c.Y])
    FP = np.stack([np.column_stack([D[f"{f}_{y}"] > 0 for y in c.Y]) for f in FUELS], axis=2)
    import p0_pilot as pp
    dup = pp.raw_dup_flags(D.index.to_numpy()).to_numpy()
    R = classify_window(I, G, FP, dup, D.grp.to_numpy())
    e = R[R["class"] != ""]
    summ = pd.DataFrame({"class": list("abcdef"), "n": [int((e["class"] == k).sum()) for k in "abcdef"]})
    summ["pct_of_extreme"] = 100 * summ.n / len(e)
    summ.loc[len(summ)] = ["tổng ca cực trị", len(e), 100 * len(e) / len(D)]
    summ.loc[len(summ)] = ["f chỉ vì cặp cuối chưa phân", int((e["class"].eq("f") & e.only_last_pair_undecided).sum()), np.nan]
    p0 = pd.read_csv(c.TOP / "P0" / "tail_cases.csv")
    summ.loc[len(summ)] = ["đối chiếu P0: số ca cực trị", len(p0), np.nan]
    with open(c.P1 / "tail_rules_dryrun.csv", "w", encoding="utf-8", newline="") as fh:
        fh.write(f"# {c.HEAD} Chạy thử T = 3, chỉ để kiểm mã.\n"); summ.to_csv(fh, index=False)
    print(summ.to_string())
