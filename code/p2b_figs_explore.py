"""N09 P2b A4 — bộ hình THĂM DÒ từ tập đã nhìn CY2015–17 → P2/figs_explore/ (PNG + CSV).
(1) ma trận chuyển trạng thái đạt/vượt (lõi, CP0 kỳ 2024–29; CP0+CP1 kỳ 2030–34; gộp 2 cặp);
(2) D3obs và tổng tiền phạt theo luật: 1 năm / TB 2 năm / dung sai 5 % / 10 % (đọc P1/rules_seen.csv, lõi, 2024–29);
(3) t* theo loại toà: t*_obs (đường tần suất, PAV, cắt 10 %) và t*_M0 (P1/rules_seen.csv, 1 năm, α 10 %, không sốc / β = 1,0). Bootstrap 2.000, seed 20261203."""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import p1_common as c, p2_common as q

OUT = q.P2 / "figs_explore"; OUT.mkdir(exist_ok=True); TAG = "THĂM DÒ (tập đã nhìn CY2015–17)"; PAIRS = ((2015, 2016), (2016, 2017))


def write(df, fn):
    with open(OUT / fn, "w", encoding="utf-8", newline="") as fh:
        fh.write(f"# {TAG}\n"); df.to_csv(fh, index=False)


def main():
    D = c.build(); C = D[D.core]
    # (1) ma trận chuyển
    rows = []; fig, axs = plt.subplots(1, 2, figsize=(8, 3.6))
    for ax, per in zip(axs, c.PER):
        A = C[C[f"in_{per}"]]; L = A[f"L_mix_{per}"].to_numpy()
        sa = np.concatenate([A[f"I_{per}_{a}"].to_numpy() > L for a, _ in PAIRS]); sb = np.concatenate([A[f"I_{per}_{b}"].to_numpy() > L for _, b in PAIRS])
        M = np.array([[(~sa & ~sb).sum(), (~sa & sb).sum()], [(sa & ~sb).sum(), (sa & sb).sum()]]); Pm = M / M.sum(axis=1, keepdims=True)
        for i, fr in enumerate(("đạt", "vượt")):
            for j, to in enumerate(("đạt", "vượt")):
                rows.append({"kỳ": c.PERNAME[per], "từ": fr, "sang": to, "n": int(M[i, j]), "% theo hàng": 100 * Pm[i, j], "n_toà": len(A)})
        ax.imshow(Pm, cmap="Blues", vmin=0, vmax=1)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{100*Pm[i,j]:.1f} %\n(n = {M[i,j]})", ha="center", va="center", color="white" if Pm[i, j] > 0.5 else "black", fontsize=9)
        ax.set_xticks([0, 1], ["đạt năm sau", "vượt năm sau"]); ax.set_yticks([0, 1], ["đang đạt", "đang vượt"]); ax.set_title(f"kỳ {c.PERNAME[per]} (n toà = {len(A)})", fontsize=9)
    fig.suptitle(f"{TAG}: ma trận chuyển trạng thái, lớp lõi, gộp 2015→16 và 2016→17", fontsize=8); fig.tight_layout(); fig.savefig(OUT / "fig1_transition_matrix.png", dpi=150); plt.close(fig)
    write(pd.DataFrame(rows), "fig1_transition_matrix.csv")
    # (2) D3obs theo luật
    R = pd.read_csv(c.P1 / "rules_seen.csv", comment="#")
    R = R[(R.part == "B luật") & (R.period == "2024–29") & R.layer.str.startswith("lớp lõi") & R.metric.str.match(r"D3 quan sát|tổng tiền phạt")]
    write(R[["rule", "metric", "value", "lo", "hi", "n_bldg"]], "fig2_d3obs_by_rule.csv")
    order = ["1 năm (hiện hành)", "TB 2 năm", "dung sai 5 %", "dung sai 10 %"]; fig, axs = plt.subplots(1, 2, figsize=(8, 3.4))
    for ax, met, yl in ((axs[0], "D3 quan sát", "D3obs (%)"), (axs[1], "tổng tiền phạt", "tổng tiền phạt / luật 1 năm")):
        s = R[R.metric.str.startswith(met)].set_index("rule").loc[order]
        ax.bar(range(4), s.value, yerr=[s.value - s.lo, s.hi - s.value], color=["grey", "C0", "C1", "C1"]); ax.set_xticks(range(4), order, fontsize=7, rotation=15); ax.set_ylabel(yl)
    fig.suptitle(f"{TAG}: luật xét 2016→2017, lớp lõi CP0, kỳ 2024–29 (P1/rules_seen.csv)", fontsize=8); fig.tight_layout(); fig.savefig(OUT / "fig2_d3obs_by_rule.png", dpi=150); plt.close(fig)
    # (3) t* theo loại toà
    rows = []; A = C[C.in_p1]
    for gname in ("Multifamily Housing", "Office", "TẤT CẢ"):
        G = A if gname == "TẤT CẢ" else A[A.grp.eq(gname)]
        def f(d):
            L = d.L_mix_p1.to_numpy(); x = np.concatenate([d[f"I_p1_{a}"].to_numpy() / L for a, _ in PAIRS]); y = np.concatenate([d[f"I_p1_{b}"].to_numpy() > L for _, b in PAIRS]).astype(float)
            return {"t": q.freq_curve(x, y)[1]}
        r = c.boot_rows(f, G, c.NBOOT); rows.append({"loại": gname, "cách": "t*_obs (tần suất, CP0 lõi)", "value": r["t"], "lo": r["t_lo"], "hi": r["t_hi"], "n_bldg": len(G)})
    T = pd.read_csv(c.P1 / "rules_seen.csv", comment="#")
    T = T[(T.part == "A t*") & (T.period == "2024–29") & T.layer.str.startswith("lớp lõi") & (T.rule == "1 năm") & (T.alpha_pct == 10) & T.common_shock.isin(["không", "β = 1,0"])]
    for _, t in T.iterrows():
        rows.append({"loại": t.group, "cách": f"t*_M0 (cú sốc: {t.common_shock}; toàn lõi)", "value": t.value, "lo": t.lo, "hi": t.hi, "n_bldg": t.n_bldg})
    S = pd.DataFrame(rows); write(S, "fig3_tstar_by_type.csv")
    fig, ax = plt.subplots(figsize=(6.5, 3.4)); meth = list(dict.fromkeys(S["cách"])); types = ["Multifamily Housing", "Office", "TẤT CẢ"]
    for k, m in enumerate(meth):
        s = S[S["cách"] == m].set_index("loại").reindex(types); xx = np.arange(3) + (k - 1) * 0.25
        ax.errorbar(xx, s.value, yerr=[s.value - s.lo, s.hi - s.value], fmt="o", label=m, capsize=3)
    ax.set_xticks(range(3), types); ax.set_ylabel("t* = I/L (α = 10 %)"); ax.legend(fontsize=7)
    ax.set_title(f"{TAG}: biên an toàn theo loại toà, kỳ 2024–29, luật 1 năm", fontsize=8); fig.tight_layout(); fig.savefig(OUT / "fig3_tstar_by_type.png", dpi=150); plt.close(fig)
    print(pd.DataFrame(rows).round(3).to_string())


if __name__ == "__main__":
    main()
