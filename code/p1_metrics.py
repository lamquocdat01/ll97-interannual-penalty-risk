"""N09 P1 Việc 3 — D1–D4 trên tập đã nhìn (THĂM DÒ). Định nghĩa: P1/METRICS_N09.md. Giới hạn chính = L_mix (theo diện tích từng loại).
Ra P1/metrics_seen.csv (metric, period, layer, sub, value, lo, hi, n). Dùng: python p1_metrics.py [--nboot 2000] [--check]"""
import argparse
import numpy as np, pandas as pd
import p1_common as c

BINS = [0, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, np.inf]
BLAB = ["<0,7", "0,7–0,8", "0,8–0,9", "0,9–1,0", "1,0–1,1", "1,1–1,2", "1,2–1,3", "≥1,3"]
COV = (50, 80, 90, 95)


def ratio_dists(D, per):
    """Phân phối tỉ số đã bỏ xu hướng (gộp hai cặp) theo nhóm loại toà, đã sắp xếp."""
    la, _ = c.detr(D, per, 2015, 2016); lb, _ = c.detr(D, per, 2016, 2017); g = D.grp.to_numpy()
    return {k: np.sort(np.exp(np.concatenate([la[g == k], lb[g == k]]))) for k in np.unique(g)}, la, lb


def moments(R, cth):
    """P(R > c), E[(R−c)+], E[(R−c)+²] với c là vector."""
    n = len(R); k = np.searchsorted(R, cth, side="right"); s1 = np.concatenate([[0], np.cumsum(R)]); s2 = np.concatenate([[0], np.cumsum(R * R)])
    cnt = n - k; t1 = s1[-1] - s1[k]; t2 = s2[-1] - s2[k]
    return cnt / n, (t1 - cth * cnt) / n, (t2 - 2 * cth * t1 + cth ** 2 * cnt) / n


def metrics(D, per, layer_mask, aset):
    """D: bảng toà (có thể là mẫu bootstrap). layer_mask, aset: mảng bool. Trả dict."""
    Dl = D[layer_mask]; A = aset[layer_mask]
    L = Dl[f"L_mix_{per}"].to_numpy(); G = Dl.gfa_2017.to_numpy(); g = Dl.grp.to_numpy()
    I = {y: Dl[f"I_{per}_{y}"].to_numpy() for y in c.Y}
    dist, la, lb = ratio_dists(Dl, per)
    out = {}
    # ---- D1 quan sát (thô và đã bỏ xu hướng chung), gộp hai cặp
    for tag, (Ia, Ib) in {"thô": ((I[2015], I[2016]), (I[2016], I[2017])),
                          "bỏ xu hướng": ((I[2015], I[2015] * np.exp(la)), (I[2016], I[2016] * np.exp(lb)))}.items():
        sa = np.concatenate([Ia[0] > L, Ib[0] > L])[np.concatenate([A, A])]; sb = np.concatenate([Ia[1] > L, Ib[1] > L])[np.concatenate([A, A])]
        out[f"D1 tỉ lệ đổi trạng thái/cặp ({tag})|tất cả"] = 100 * (sa != sb).mean()
        out[f"D1 P(vượt năm sau khi đang đạt) ({tag})|tất cả"] = 100 * (sb[~sa]).mean() if (~sa).any() else np.nan
        out[f"D1 P(đạt năm sau khi đang vượt) ({tag})|tất cả"] = 100 * (~sb[sa]).mean() if sa.any() else np.nan
        if tag == "thô":
            x = np.concatenate([I[2015] / L, I[2016] / L])[np.concatenate([A, A])]; bi = np.digitize(x, BINS[1:-1])
            for j, lab in enumerate(BLAB):
                m = bi == j; out[f"D1 tỉ lệ đổi trạng thái/cặp (thô)|I/L {lab}"] = 100 * (sa[m] != sb[m]).mean() if m.sum() >= 10 else np.nan
            gg = np.concatenate([g, g])[np.concatenate([A, A])]
            for t in ("Multifamily Housing", "Office"):
                m = gg == t; out[f"D1 tỉ lệ đổi trạng thái/cặp (thô)|{t}"] = 100 * (sa[m] != sb[m]).mean() if m.sum() >= 10 else np.nan
    # D3 quan sát: tiền phạt năm b của toà đang đạt ở năm a / tổng tiền phạt năm b (gộp hai cặp)
    num = den = 0.0
    for a, b in ((2015, 2016), (2016, 2017)):
        P = c.PEN * np.maximum(0, I[b] - L) * G; num += P[A & (I[a] <= L)].sum(); den += P[A].sum()
    out["D3 phần tiền phạt bất ngờ, quan sát (thô)|tất cả"] = 100 * num / den if den > 0 else np.nan
    # ---- D2, D3 mô hình M0 (năm gốc 2017; r ~ phân phối thực nghiệm của nhóm, đã bỏ xu hướng)
    I0 = I[2017]; cth = L / I0; p_ex = np.empty(len(Dl)); m1 = np.empty(len(Dl)); m2 = np.empty(len(Dl))
    for k, R in dist.items():
        m = g == k; p_ex[m], m1[m], m2[m] = moments(R, cth[m])
    comp = I0 <= L; p_flip = np.where(comp, p_ex, 1 - p_ex)
    EP = c.PEN * G * I0 * m1; SDP = c.PEN * G * I0 * np.sqrt(np.maximum(m2 - m1 ** 2, 0))
    out["D2 xác suất đổi trạng thái TB (mô hình)|tất cả"] = 100 * p_flip[A].mean()
    out["D2 P(vượt năm sau) TB của toà đang đạt|tất cả"] = 100 * p_ex[A & comp].mean() if (A & comp).any() else np.nan
    out["D2 % toà có p_i ≥ 10 %|tất cả"] = 100 * (p_flip[A] >= 0.10).mean()
    out["D2 % toà có p_i ≥ 25 %|tất cả"] = 100 * (p_flip[A] >= 0.25).mean()
    out["D3 phần tiền phạt bất ngờ (mô hình)|tất cả"] = 100 * EP[A & comp].sum() / EP[A].sum() if EP[A].sum() > 0 else np.nan
    ex = A & ~comp
    out["D3 CV tiền phạt năm sau, trung vị toà đang vượt|tất cả"] = np.median(SDP[ex] / EP[ex]) if ex.any() else np.nan
    # ---- D4 vùng không phân định nhiều mức phủ (năm 2017, tiền phạt thật 2017) + dải bền
    Pn = c.PEN * np.maximum(0, I0 - L) * G
    for cov in COV:
        lo = np.empty(len(Dl)); hi = np.empty(len(Dl)); a_ = (100 - cov) / 200
        for k, R in dist.items():
            m = g == k; lo[m], hi[m] = np.quantile(R, [a_, 1 - a_])
        z = (I0 >= L / hi) & (I0 <= L / lo)
        out[f"D4 % toà trong vùng|phủ {cov} %"] = 100 * z[A].mean(); out[f"D4 % tiền phạt trong vùng|phủ {cov} %"] = 100 * Pn[A & z].sum() / Pn[A].sum()
    lo = np.empty(len(Dl)); hi = np.empty(len(Dl))
    for k, R in dist.items():
        m = g == k; lr = np.log(R); s = 1.4826 * np.median(np.abs(lr - np.median(lr))); lo[m], hi[m] = np.exp(-1.96 * s), np.exp(1.96 * s)
    z = (I0 >= L / hi) & (I0 <= L / lo)
    out["D4 % toà trong vùng|dải bền ±1,96σ"] = 100 * z[A].mean(); out["D4 % tiền phạt trong vùng|dải bền ±1,96σ"] = 100 * Pn[A & z].sum() / Pn[A].sum()
    return out


def run(nboot, check=False, D=None):
    D = c.build() if D is None else D; rows = []
    for per in c.PER:
        aset_all = D[f"in_{per}"].to_numpy()
        for ln, f in c.LAYERS.items():
            def fn(Db, ln=ln, f=f, per=per):
                return metrics(Db, per, c.LAYERS[ln](Db), Db[f"in_{per}"].to_numpy())
            r = c.boot_rows(fn, D, nboot)
            n = int((aset_all & f(D)).sum())
            for k in r:
                if k.endswith("_lo") or k.endswith("_hi"):
                    continue
                met, sub = k.split("|")
                rows.append({"metric": met, "period": c.PERNAME[per], "layer": ln, "sub": sub, "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": n})
    M = pd.DataFrame(rows)
    if not check:
        with open(c.P1 / "metrics_seen.csv", "w", encoding="utf-8", newline="") as fh:
            fh.write(f"# {c.HEAD}\n"); M.to_csv(fh, index=False)
    return M


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--nboot", type=int, default=c.NBOOT); a.add_argument("--check", action="store_true"); o = a.parse_args()
    M = run(o.nboot, o.check)
    pd.set_option("display.width", 250)
    print(M[M["sub"].isin(["tất cả", "phủ 95 %", "phủ 50 %", "dải bền ±1,96σ"])].round(2).to_string(max_colwidth=60))
