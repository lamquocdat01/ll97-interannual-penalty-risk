"""N09 P2 — hàm dùng chung: hồi quy đơn điệu (PAV), đường tần suất vượt năm sau theo I/L và điểm cắt t*_obs,
các đại lượng chuyển trạng thái quan sát (D1, D3obs, H6). Không sửa mã cũ: import p1_common."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); import p1_common as c

P2 = c.TOP / "P2"; P2.mkdir(exist_ok=True); (P2 / "figs").mkdir(exist_ok=True)
EDGES = np.round(np.arange(0.60, 1.0001, 0.02), 2)          # bin 0,02 trên [0,6; 1,0]
ALPHA = 0.10


def pav(y, w):
    """Hồi quy đơn điệu không giảm có trọng số (pool-adjacent-violators)."""
    v = list(map(float, y)); ww = list(map(float, w)); cnt = [1] * len(v); i = 0
    while i < len(v) - 1:
        if v[i] > v[i + 1] + 1e-15:
            nw = ww[i] + ww[i + 1]; v[i] = (v[i] * ww[i] + v[i + 1] * ww[i + 1]) / nw; ww[i] = nw; cnt[i] += cnt[i + 1]
            del v[i + 1], ww[i + 1], cnt[i + 1]; i = max(i - 1, 0)
        else:
            i += 1
    return np.repeat(v, cnt)


def freq_curve(x, y):
    """x = I_t/L, y = 1[vượt năm sau] cho các quan sát đang đạt hoặc vượt. Trả bảng bin, tần suất, PAV và t*_obs
    (điểm đường PAV, nội suy tuyến tính giữa tâm bin, lần đầu đạt 10 %; NaN nếu không cắt trong [0,6; 1,0])."""
    b = np.digitize(x, EDGES) - 1; ok = (b >= 0) & (b < len(EDGES) - 1)
    rows = []
    for j in range(len(EDGES) - 1):
        m = ok & (b == j); rows.append({"lo": EDGES[j], "hi": EDGES[j + 1], "center": (EDGES[j] + EDGES[j + 1]) / 2, "n": int(m.sum()), "rate": y[m].mean() if m.any() else np.nan})
    T = pd.DataFrame(rows); k = T.n > 0
    T.loc[k, "pav"] = pav(T.rate[k].to_numpy(), T.n[k].to_numpy())
    return T, tstar_from(T)


def tstar_from(T):
    t = T.dropna(subset=["pav"]); xc, f = t.center.to_numpy(), t.pav.to_numpy()
    idx = np.where(f >= ALPHA)[0]
    if len(idx) == 0:
        return np.nan
    j = idx[0]
    if j == 0:
        return float(EDGES[0])          # bị cắt: đường đã ≥ 10 % ngay ở bin đầu, ghi là "≤ 0,60"
    return xc[j - 1] + (ALPHA - f[j - 1]) * (xc[j] - xc[j - 1]) / (f[j] - f[j - 1]) if f[j] > f[j - 1] else xc[j]


def transitions(Ia, Ib, L, G):
    """Một cặp năm: trả mảng trạng thái, tiền phạt năm sau."""
    sa, sb = Ia > L, Ib > L; Pb = c.PEN * np.maximum(0, Ib - L) * G
    return sa, sb, Pb


def obs_metrics(pairs):
    """pairs: list of (Ia, Ib, L, G). Gộp các cặp. Trả D1, P(vượt|đạt), H6 = P(đạt|vượt), D3obs (%)."""
    SA, SB, P = [], [], []
    for Ia, Ib, L, G in pairs:
        sa, sb, Pb = transitions(Ia, Ib, L, G); SA.append(sa); SB.append(sb); P.append(Pb)
    sa, sb, P = np.concatenate(SA), np.concatenate(SB), np.concatenate(P)
    return {"D1": 100 * (sa != sb).mean(), "P_vuot_khi_dat": 100 * sb[~sa].mean() if (~sa).any() else np.nan,
            "H6_P_dat_khi_vuot": 100 * (~sb[sa]).mean() if sa.any() else np.nan,
            "D3obs": 100 * P[~sa].sum() / P.sum() if P.sum() > 0 else np.nan, "n_obs": len(sa), "n_vuot_goc": int(sa.sum())}
