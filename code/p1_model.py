"""N09 P1 Việc 4 — kiểm giả định và calibration mô hình dao động (THĂM DÒ, tập đã nhìn). Mô tả: P1/MODEL_N09.md.
Mô hình (dự báo đổi trạng thái trên thang đã bỏ xu hướng chung):
  M0 phân phối thực nghiệm log r theo nhóm loại toà;
  M1 như M0, phân tầng thêm theo bin z = I_gốc/L (<0,8; 0,8–1,0; 1,0–1,2; ≥1,2), tầng < 100 quan sát gộp về nhóm;
  M2 vị trí–thang đo: log r = α_g + β·log(I_gốc/L) + s_g·ε, ε thực nghiệm (gộp), s_g = 1,4826·MAD phần dư theo nhóm;
  M3 (thêm sau khi thấy D3 lệch): log r = α_g + β·log(I_gốc/L) + δ·log GFA + s(GFA, g)·ε, log s = γ0 + γ_g + γ1·log GFA (hồi quy log|phần dư|).
Thêm kiểm dự báo D3: mô phỏng 1.000 lần từ mô hình, so D3 quan sát của cặp dự báo (phân vị của giá trị quan sát trong phân phối mô phỏng).
Calibration: ước trên cặp F, dự báo cặp T (2015→16 ↔ 2016→17). G1: |TB p − tần suất thật| ≤ 2 điểm % ở cả hai chiều.
Ra P1/calibration.csv, P1/model_checks.csv, P1/figs/reliability.png + reliability.csv. Dùng: python p1_model.py [--nboot 2000] [--check]"""
import argparse
import numpy as np, pandas as pd
from scipy import stats
import p1_common as c

ZB = [0.8, 1.0, 1.2]; PB = [0, 0.01, 0.05, 0.10, 0.20, 0.30, 0.50, 0.70, 0.90, 1.0001]
PAIRS = {"a": (2015, 2016), "b": (2016, 2017)}


def pair_data(D, per, k):
    a, b = PAIRS[k]; lr, med = c.detr(D, per, a, b)
    return D[f"I_{per}_{a}"].to_numpy(), lr, D[f"L_mix_{per}"].to_numpy(), D.grp.to_numpy(), np.exp(med)


def _m3_design(z, lg, g, u):
    X = np.column_stack([z, lg] + [(g == k).astype(float) for k in u]); Z = np.column_stack([np.ones(len(lg)), lg] + [(g == k).astype(float) for k in u[1:]])
    return X, Z


def fit(model, Ib, lr, L, g, lg=None):
    z = np.log(Ib / L)
    if model == "M3":
        u = np.unique(g); X, Z = _m3_design(z, lg, g, u); coef, *_ = np.linalg.lstsq(X, lr, rcond=None); res = lr - X @ coef
        gam, *_ = np.linalg.lstsq(Z, np.log(np.abs(res - np.median(res)) + 1e-6), rcond=None); sc = np.exp(Z @ gam)
        return {"u": u, "coef": coef, "gam": gam, "eps": np.sort(res / sc)}
    if model == "M0":
        return {"d": {k: np.sort(lr[g == k]) for k in np.unique(g)}}
    if model == "M1":
        bi = np.digitize(Ib / L, ZB); d = {}
        for k in np.unique(g):
            for j in range(len(ZB) + 1):
                m = (g == k) & (bi == j); d[(k, j)] = np.sort(lr[m] if m.sum() >= 100 else lr[g == k])
        return {"d": d}
    X = np.column_stack([z] + [(g == k).astype(float) for k in np.unique(g)])
    coef, *_ = np.linalg.lstsq(X, lr, rcond=None); beta = coef[0]; alpha = dict(zip(np.unique(g), coef[1:]))
    res = lr - X @ coef; s = {k: 1.4826 * np.median(np.abs(res[g == k] - np.median(res[g == k]))) for k in np.unique(g)}
    eps = np.sort(np.concatenate([res[g == k] / s[k] for k in s]))
    return {"beta": beta, "alpha": alpha, "s": s, "eps": eps}


def loc_scale(model, P, Ib, L, g, lg):
    z = np.log(Ib / L)
    if model == "M3":
        X, Z = _m3_design(z, lg, g, P["u"]); return X @ P["coef"], np.exp(Z @ P["gam"])
    mu = np.array([P["alpha"].get(k, np.nan) for k in g]) + P["beta"] * z; return mu, np.array([P["s"].get(k, np.nan) for k in g])


def sample(model, P, Ib, L, g, lg, rng):
    """Một lần rút log r cho mọi toà từ mô hình."""
    if model in ("M2", "M3"):
        mu, sc = loc_scale(model, P, Ib, L, g, lg); return mu + sc * P["eps"][rng.integers(0, len(P["eps"]), len(Ib))]
    if model == "M0":
        keys = np.asarray(g).astype(str); dd = {str(k): v for k, v in P["d"].items()}
    else:
        bi = np.digitize(Ib / L, ZB); keys = np.array([f"{a}|{int(b)}" for a, b in zip(g, bi)]); dd = {f"{k[0]}|{int(k[1])}": v for k, v in P["d"].items()}
    out = np.empty(len(Ib))
    for k in np.unique(keys):
        m = keys == k; R = dd[k]; out[m] = R[rng.integers(0, len(R), m.sum())]
    return out


def predict(model, P, Ib, L, g, lg=None):
    """P(log r > log(L/Ib)) cho từng toà."""
    th = np.log(L / Ib); p = np.full(len(Ib), np.nan); u = np.unique(g)
    if model in ("M2", "M3"):
        mu, sc = loc_scale(model, P, Ib, L, g, lg); return 1 - np.searchsorted(P["eps"], (th - mu) / sc, side="right") / len(P["eps"])
    if model == "M0":
        for k in u:
            m = g == k; R = P["d"].get(k)
            if R is not None: p[m] = 1 - np.searchsorted(R, th[m], side="right") / len(R)
    elif model == "M1":
        bi = np.digitize(Ib / L, ZB)
        for k in u:
            for j in range(len(ZB) + 1):
                m = (g == k) & (bi == j); R = P["d"].get((k, j))
                if R is not None and m.any(): p[m] = 1 - np.searchsorted(R, th[m], side="right") / len(R)
    return p


def calib(D, per, model, F, T, raw=False):
    IbF, lrF, LF, gF, _ = pair_data(D, per, F); IbT, lrT, LT, gT, medT = pair_data(D, per, T); lg = np.log(D.gfa_2017.to_numpy())
    P = fit(model, IbF, lrF, LF, gF, lg); pex = predict(model, P, IbT, LT, gT, lg)
    It = IbT * np.exp(lrT) * (medT if raw else 1.0)           # raw: giữ cú sốc chung thật của cặp T (mô hình không biết)
    s0 = IbT > LT; s1 = It > LT; pf = np.where(s0, 1 - pex, pex); y = (s0 != s1).astype(float)
    return pf, y, s0


def d3_check(D, per, model, F, T, nsim=1000):
    """Kiểm dự báo D3 (phần tiền phạt bất ngờ) trên tập tiền phạt của kỳ: quan sát vs phân phối mô phỏng từ mô hình ước trên cặp F."""
    IbF, lrF, LF, gF, _ = pair_data(D, per, F); IbT, lrT, LT, gT, _ = pair_data(D, per, T); lg = np.log(D.gfa_2017.to_numpy()); G = D.gfa_2017.to_numpy()
    A = D[f"in_{per}"].to_numpy(); comp = IbT <= LT; P = fit(model, IbF, lrF, LF, gF, lg); rng = np.random.default_rng(c.SEED)
    Po = c.PEN * np.maximum(0, IbT * np.exp(lrT) - LT) * G; obs = 100 * Po[A & comp].sum() / Po[A].sum(); sims, tot = [], []
    for _ in range(nsim):
        Ps = c.PEN * np.maximum(0, IbT * np.exp(sample(model, P, IbT, LT, gT, lg, rng)) - LT) * G; sims.append(100 * Ps[A & comp].sum() / Ps[A].sum()); tot.append(Ps[A].sum())
    sims = np.array(sims)
    return {"D3_obs": obs, "D3_sim_med": np.median(sims), "D3_sim_p05": np.quantile(sims, 0.05), "D3_sim_p95": np.quantile(sims, 0.95),
            "D3_obs_percentile": (sims < obs).mean(), "tongphat_obs_over_sim": Po[A].sum() / np.median(tot)}


def summ(pf, y, s0):
    return {"obs": 100 * y.mean(), "pred": 100 * pf.mean(), "bias": 100 * (pf.mean() - y.mean()), "brier": np.mean((pf - y) ** 2),
            "obs_dat": 100 * y[~s0].mean(), "pred_dat": 100 * pf[~s0].mean(), "obs_vuot": 100 * y[s0].mean(), "pred_vuot": 100 * pf[s0].mean()}


def checks(D):
    rows = []
    for per in c.PER:
        la, _ = c.detr(D, per, 2015, 2016); lb, _ = c.detr(D, per, 2016, 2017); L = D[f"L_mix_{per}"].to_numpy()
        rows += [{"check": "(a) tương quan log r_a, log r_b (Pearson)", "period": c.PERNAME[per], "value": np.corrcoef(la, lb)[0, 1]},
                 {"check": "(a) tương quan log r_a, log r_b (Spearman)", "period": c.PERNAME[per], "value": stats.spearmanr(la, lb)[0]}]
        for k, (a, b) in PAIRS.items():
            lr = la if k == "a" else lb; z = np.log(D[f"I_{per}_{a}"].to_numpy() / L)
            sl = np.polyfit(z, lr, 1)[0]; rows.append({"check": f"(a) hệ số dốc log r theo log(I/L), cặp {a}→{b}", "period": c.PERNAME[per], "value": sl})
            bi = np.digitize(np.exp(z), ZB)
            for j, lab in enumerate(["<0,8", "0,8–1,0", "1,0–1,2", "≥1,2"]):
                m = bi == j; rows.append({"check": f"(a) trung vị log r theo bin I/L {lab}, cặp {a}→{b}", "period": c.PERNAME[per], "value": np.median(lr[m]), "n": int(m.sum())})
        x = np.concatenate([la, lb]); rs = lambda v: 1.4826 * np.median(np.abs(v - np.median(v)))
        grp2 = np.concatenate([D.grp.to_numpy()] * 2)
        for k in pd.Series(grp2).value_counts().index:
            m = grp2 == k; rows.append({"check": f"(b) σ bền theo loại: {k}", "period": c.PERNAME[per], "value": rs(x[m]), "n": int(m.sum() / 2)})
        size = np.concatenate([pd.qcut(D.gfa_2017, 3, labels=["nhỏ", "vừa", "lớn"]).astype(str).to_numpy()] * 2)
        for k in ("nhỏ", "vừa", "lớn"):
            m = size == k; rows.append({"check": f"(b) σ bền theo quy mô GFA (tam phân vị): {k}", "period": c.PERNAME[per], "value": rs(x[m]), "n": int(m.sum() / 2)})
        Eg = D[[f"E_{per}_gas_{y}" for y in c.Y]].sum(axis=1); Ee = D[[f"E_{per}_elec_{y}" for y in c.Y]].sum(axis=1)
        Es = D[[f"E_{per}_steam_{y}" for y in c.Y]].sum(axis=1); Et = D[[f"E_{per}_{y}" for y in c.Y]].sum(axis=1)
        dom = pd.concat([Eg / Et, Ee / Et, Es / Et, 1 - (Eg + Ee + Es) / Et], axis=1, keys=["gas", "điện", "steam", "dầu"]).idxmax(axis=1).to_numpy()
        dom2 = np.concatenate([dom] * 2)
        for k in ("gas", "điện", "steam", "dầu"):
            m = dom2 == k; rows.append({"check": f"(b) σ bền theo nhiên liệu chiếm ưu thế: {k}", "period": c.PERNAME[per], "value": rs(x[m]) if m.any() else np.nan, "n": int(m.sum() / 2)})
        g = D.grp.to_numpy(); fl = stats.fligner(*[x[grp2 == k] for k in np.unique(g)])
        rows.append({"check": "(b) Fligner–Killeen đồng nhất phương sai theo loại toà: p", "period": c.PERNAME[per], "value": fl.pvalue})
        ks = stats.ks_2samp(la, lb); rows += [{"check": "(c) KS hai cặp năm: D", "period": c.PERNAME[per], "value": ks.statistic},
                                             {"check": "(c) KS hai cặp năm: p", "period": c.PERNAME[per], "value": ks.pvalue},
                                             {"check": "(c) σ bền cặp 2015→16 / 2016→17", "period": c.PERNAME[per], "value": rs(la) / rs(lb)}]
    return pd.DataFrame(rows)


def main(nboot, check):
    D = c.build(); out = []; rel = []
    for per in c.PER:
        for model in ("M0", "M1", "M2", "M3"):
            for F, T in (("a", "b"), ("b", "a")):
                for raw in (False, True):
                    if raw and model != "M0":
                        continue
                    pf, y, s0 = calib(D, per, model, F, T, raw); r = summ(pf, y, s0)
                    rng = np.random.default_rng(c.SEED); B = []
                    for _ in range(nboot):
                        ix = rng.integers(0, len(D), len(D)); pf2, y2, _ = calib(D.iloc[ix], per, model, F, T, raw); B.append(100 * (pf2.mean() - y2.mean()))
                    r["bias_lo"], r["bias_hi"] = np.quantile(B, [0.025, 0.975])
                    cp0 = D[f"in_{per}"].to_numpy(); r["bias_tap_tien_phat"] = 100 * (pf[cp0].mean() - y[cp0].mean())
                    if not raw:
                        r.update(d3_check(D, per, model, F, T))
                    out.append({"period": c.PERNAME[per], "model": model, "fit": f"{PAIRS[F][0]}→{PAIRS[F][1]}", "predict": f"{PAIRS[T][0]}→{PAIRS[T][1]}",
                                "target": "thô (có cú sốc chung)" if raw else "bỏ xu hướng chung", "n": len(D), **r})
                    if not raw:
                        bi = np.digitize(pf, PB[1:-1])
                        for j in range(len(PB) - 1):
                            m = bi == j
                            if m.any():
                                rel.append({"period": c.PERNAME[per], "model": model, "predict": f"{PAIRS[T][0]}→{PAIRS[T][1]}", "p_bin": f"[{PB[j]:.2f}, {min(PB[j+1],1):.2f})",
                                            "n": int(m.sum()), "pred_mean": pf[m].mean(), "obs_rate": y[m].mean()})
    C = pd.DataFrame(out); R = pd.DataFrame(rel); K = checks(D)
    pd.set_option("display.width", 250); print(C.round(3).to_string()); print(K.round(4).to_string())
    if check:
        return C
    for df, nm in ((C, "calibration.csv"), (K, "model_checks.csv"), (R, "figs/reliability.csv")):
        with open(c.P1 / nm, "w", encoding="utf-8", newline="") as fh:
            fh.write(f"# {c.HEAD}\n"); df.to_csv(fh, index=False)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(9, 4), sharey=True)
    for ax, per in zip(axs, c.PERNAME.values()):
        for (model, pr), d in R[R.period == per].groupby(["model", "predict"]):
            ax.plot(d.pred_mean, d.obs_rate, marker="o" if pr.startswith("2016") else "s", ms=4, lw=1, label=f"{model}, dự báo {pr}")
        ax.plot([0, 1], [0, 1], "k--", lw=0.8); ax.set_title(f"Kỳ {per}"); ax.set_xlabel("xác suất đổi trạng thái dự báo")
    axs[0].set_ylabel("tần suất đổi trạng thái thật"); axs[1].legend(fontsize=7)
    fig.suptitle("THĂM DÒ (tập đã nhìn): reliability, ước trên một cặp năm, dự báo cặp còn lại", fontsize=9); fig.tight_layout()
    c.FIG.mkdir(exist_ok=True); fig.savefig(c.FIG / "reliability.png", dpi=150)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--nboot", type=int, default=c.NBOOT); a.add_argument("--check", action="store_true"); o = a.parse_args()
    main(o.nboot, o.check)
