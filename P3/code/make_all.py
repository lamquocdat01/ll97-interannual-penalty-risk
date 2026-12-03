"""N09 P3 Việc 3 — mọi hình (F1–F6) và bảng (T1–T4) của bản thảo v0, MỘT lệnh:  python P3/code/make_all.py
Không tính đại lượng chính mới. Nguồn: s0/filter_counts.csv, P1/scope_counts.csv, P1/metrics_seen.csv, P1/rules_seen.csv, P1/calibration.csv,
P2/seen_reference.csv, P2/figs_explore/fig3_tstar_by_type.csv, P2/dof_flips.csv, P2/dof_ratios.csv, P2/dof_tail.csv, P1/tail_rules_dryrun.csv,
P2/dryrun_seen/secondary.csv, P2/PREREG_P2_N09.md (băm). F2 và F3 chạy lại đúng mã cũ (p1_common.build, p1_common.detr, phân loại đuôi P0) để lấy dữ liệu vẽ.
Nhãn bằng chứng: LL84 CY2015–17 = exploratory; DOF = pre-registered fallback, hypothetical p85 threshold; H1–H6 = pre-registered, not yet tested."""
import sys, hashlib
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

P3 = Path(__file__).resolve().parents[1]; TOP = P3.parent; sys.path.insert(0, str(TOP / "code"))
import p1_common as c
FIG = P3 / "figs"; TAB = P3 / "tables"; FIG.mkdir(exist_ok=True); TAB.mkdir(exist_ok=True)
rd = lambda p: pd.read_csv(TOP / p, comment="#")
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
GREY, BLUE, ORANGE, GREEN = "#7f7f7f", "#1f77b4", "#ff7f0e", "#2ca02c"
PAIRS = ((2015, 2016), (2016, 2017))


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=300, bbox_inches="tight"); fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight"); plt.close(fig)


def tab(df, name, note):
    df.to_csv(TAB / f"{name}.csv", index=False, encoding="utf-8")
    with open(TAB / f"{name}.md", "w", encoding="utf-8") as fh:
        cell = lambda v: "" if (isinstance(v, float) and np.isnan(v)) else str(v).replace("|", "\\|")
        md = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join(cell(v) for v in r) + " |" for r in df.itertuples(index=False)]
        fh.write(f"<!-- {note} -->\n" + "\n".join(md) + "\n")


# ------------------------------------------------------------------ F1 sơ đồ dữ liệu và ba tầng bằng chứng
def f1():
    fig, ax = plt.subplots(figsize=(7.2, 3.6)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 6)
    def box(x, y, w, h, t, col):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=col, ec="black", lw=0.6, alpha=0.9)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=7)
    box(0.1, 4.3, 2.6, 1.4, "NYC LL84 disclosure\nCY2015, 2016, 2017\n(self-reported, by fuel)", "#dbe9f6")
    box(0.1, 2.4, 2.6, 1.4, "LL97 Covered Buildings\nList CY2025 (CP0, CP1,\nCP2, Art. 321)", "#dbe9f6")
    box(0.1, 0.5, 2.6, 1.4, "NYC DOF municipal\nbenchmarking reports\nCY2017–2025", "#fde9d9")
    box(3.4, 3.3, 2.6, 1.6, "Stable-building panel\n4,398 buildings\nLL97 intensity, mixed-use\nlimit L_mix, tail classes", "#eeeeee")
    box(3.4, 0.5, 2.6, 1.4, "City-owned panels\n2017–19 (n 1,630)\n2023–25 (n 1,167)\nGHG intensity only", "#eeeeee")
    box(6.8, 4.4, 3.1, 1.3, "Tier 1 — exploratory\nD1, D3obs, transitions,\nrule comparison, t*", "#c6dbef")
    box(6.8, 2.6, 3.1, 1.3, "Tier 2 — in-sample\ncross-pair calibration\n(fit 15→16, predict 16→17)", "#c6dbef")
    box(6.8, 0.5, 3.1, 1.6, "Tier 3 — pre-specified\ndescriptive analysis\nhypothetical p85 threshold,\nnot an LL97 limit", "#fcd5b5")
    for (x0, y0, x1, y1) in ((2.7, 5.0, 3.4, 4.3), (2.7, 3.1, 3.4, 3.8), (2.7, 1.2, 3.4, 1.2), (6.0, 4.3, 6.8, 5.0), (6.0, 3.9, 6.8, 3.2), (6.0, 1.2, 6.8, 1.2)):
        ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="->", lw=0.7))
    ax.text(5, 5.95, "H1–H6 on CY2022–24: pre-registered (self-hashed, SHA-256 962b5b7a…cb052), not yet tested", ha="center", fontsize=7, style="italic")
    save(fig, "F1_data_and_evidence")


# ------------------------------------------------------------------ F2 ma trận chuyển trạng thái theo cặp năm (chạy lại p1_common.build)
def f2(D):
    rows = []; C = D[D.core]
    fig, axs = plt.subplots(2, 2, figsize=(6.2, 5.4))
    for i, per in enumerate(c.PER):
        A = C[C[f"in_{per}"]]; L = A[f"L_mix_{per}"].to_numpy()
        for j, (a, b) in enumerate(PAIRS):
            sa = A[f"I_{per}_{a}"].to_numpy() > L; sb = A[f"I_{per}_{b}"].to_numpy() > L
            M = np.array([[(~sa & ~sb).sum(), (~sa & sb).sum()], [(sa & ~sb).sum(), (sa & sb).sum()]]); Pm = M / M.sum(axis=1, keepdims=True)
            for r_, fr in enumerate(("compliant", "over limit")):
                for s_, to in enumerate(("compliant", "over limit")):
                    rows.append({"period": c.PERNAME[per], "pair": f"{a}→{b}", "from": fr, "to": to, "n": int(M[r_, s_]), "row_pct": round(100 * Pm[r_, s_], 2), "n_buildings": len(A)})
            ax = axs[i, j]; ax.imshow(Pm, cmap="Blues", vmin=0, vmax=1)
            for r_ in range(2):
                for s_ in range(2):
                    ax.text(s_, r_, f"{100*Pm[r_,s_]:.1f}%\n(n={M[r_,s_]})", ha="center", va="center", fontsize=7, color="white" if Pm[r_, s_] > 0.5 else "black")
            ax.set_xticks([0, 1], ["compliant\nnext year", "over\nnext year"]); ax.set_yticks([0, 1], ["compliant", "over limit"])
            ax.set_title(f"{c.PERNAME[per]} limits, {a}→{b} (n={len(A)})", fontsize=8)
    fig.suptitle("Exploratory (LL84 CY2015–17), core layer", fontsize=8); fig.tight_layout(); save(fig, "F2_transition_matrix")
    tab(pd.DataFrame(rows), "F2_transition_matrix_data", "F2 data; p1_common.build() core layer; CP0 (2024–29), CP0+CP1 (2030–34). Exploratory.")


# ------------------------------------------------------------------ F3 phân phối tỉ số năm kề theo loại toà, đánh dấu đuôi
def f3(D):
    la, _ = c.detr(D, "p1", 2015, 2016); lb, _ = c.detr(D, "p1", 2016, 2017); g = D.grp.to_numpy()
    x = np.concatenate([la, lb]); gg = np.concatenate([g, g]); cls = np.concatenate([D.tail_class.to_numpy()] * 2)
    types = [("Multifamily Housing", "Multifamily"), ("Office", "Office")]; rest = ~np.isin(gg, [t for t, _ in types])
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.6), sharey=False); rows = []
    for ax, (mask, lab) in zip(axs, [(gg == types[0][0], "Multifamily"), (gg == types[1][0], "Office"), (rest, "Other types")]):
        xv = x[mask]; s = 1.4826 * np.median(np.abs(xv - np.median(xv)))
        ax.hist(np.clip(xv, -1, 1), bins=np.linspace(-1, 1, 81), color=GREY, alpha=0.8)
        for k, col in (("a", ORANGE), ("c", "red"), ("e", "black")):
            m = cls[mask] == k
            if m.any(): ax.hist(np.clip(xv[m], -1, 1), bins=np.linspace(-1, 1, 81), color=col, alpha=0.9, label=f"tail class {k}")
        ax.axvline(-1.96 * s, ls="--", lw=0.7, c=BLUE); ax.axvline(1.96 * s, ls="--", lw=0.7, c=BLUE)
        ax.set_title(f"{lab} (n pairs={mask.sum()}, robust σ={s:.3f})", fontsize=7); ax.set_xlabel("detrended log(I$_{t+1}$/I$_t$), clipped ±1")
        rows.append({"group": lab, "n_pairs": int(mask.sum()), "robust_sigma": round(s, 4), "p2.5": round(np.quantile(xv, .025), 4), "p97.5": round(np.quantile(xv, .975), 4),
                     "pct_outside_1.96sigma": round(100 * (np.abs(xv) > 1.96 * s).mean(), 2)})
    axs[0].set_ylabel("building-pairs"); axs[0].legend(fontsize=6); fig.suptitle("Exploratory (LL84 CY2015–17), all 4,398 panel buildings, 2024–29 coefficients; dashed = ±1.96 robust σ", fontsize=7)
    fig.tight_layout(); save(fig, "F3_ratio_distribution")
    tab(pd.DataFrame(rows), "F3_ratio_distribution_data", "F3 data; p1_common.detr on p1_common.build(); robust σ = 1.4826·MAD. Exploratory.")


# ------------------------------------------------------------------ F4 bốn thiết kế luật (P1/rules_seen.csv)
def f4():
    R = rd("P1/rules_seen.csv"); R = R[(R.part == "B luật") & R.layer.str.startswith("lớp lõi")]
    order = [("1 năm (hiện hành)", "1-year (current)"), ("TB 2 năm", "2-year average"), ("dung sai 5 %", "5 % tolerance"), ("dung sai 10 %", "10 % tolerance")]
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8)); rows = []
    for k, per in enumerate(("2024–29", "2030–34")):
        S = R[R.period == per].set_index(["rule", "metric"])
        d3 = [S.loc[(r, "D3 quan sát % tiền phạt bất ngờ")] for r, _ in order]; tp = [S.loc[(r, "tổng tiền phạt 2017 / luật hiện hành")] for r, _ in order]
        xx = np.arange(4) + (k - 0.5) * 0.36
        axs[0].bar(xx, [d.value for d in d3], 0.34, yerr=[[d.value - d.lo for d in d3], [d.hi - d.value for d in d3]], label=f"{per} limits", color=[BLUE, ORANGE][k], capsize=2)
        axs[1].bar(xx, [d.value for d in tp], 0.34, yerr=[[d.value - d.lo for d in tp], [d.hi - d.value for d in tp]], label=f"{per} limits", color=[BLUE, ORANGE][k], capsize=2)
        for (r, en), a, b in zip(order, d3, tp):
            rows.append({"period": per, "rule": en, "surprise_share_D3obs_pct": round(a.value, 2), "lo": round(a.lo, 2), "hi": round(a.hi, 2),
                         "total_penalty_vs_1yr": round(b.value, 3), "tp_lo": round(b.lo, 3), "tp_hi": round(b.hi, 3), "n_buildings": int(a.n_bldg)})
    for ax, yl in zip(axs, ("surprise penalty share D3obs (%)", "total penalty / 1-year rule")):
        ax.set_xticks(range(4), [e for _, e in order], rotation=15); ax.set_ylabel(yl)
    axs[1].axhline(1, c="k", lw=0.6); h_, l_ = axs[0].get_legend_handles_labels(); fig.legend(h_, l_, fontsize=7, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.06), frameon=False)  # P4fix: chú giải ra ngoài khung
    fig.suptitle("Exploratory (LL84 CY2015–17): review 2016→2017, core layer; 95 % bootstrap CI", fontsize=7); fig.tight_layout(); save(fig, "F4_rule_designs")
    tab(pd.DataFrame(rows), "F4_rule_designs_data", "F4 data from P1/rules_seen.csv (part B, core layer). Exploratory.")


# ------------------------------------------------------------------ F5 biên an toàn theo loại toà
def f5():
    S = rd("P2/figs_explore/fig3_tstar_by_type.csv"); mp = {"t*_obs (tần suất, CP0 lõi)": "observed frequency (CP0 core)",
                                                        "t*_M0 (cú sốc: không; toàn lõi)": "M0, no common shock", "t*_M0 (cú sốc: β = 1,0; toàn lõi)": "M0, HDD shock β = 1.0"}
    S["method"] = S["cách"].map(mp); S["type"] = S["loại"].replace({"TẤT CẢ": "All types", "Multifamily Housing": "Multifamily"})
    fig, ax = plt.subplots(figsize=(5.6, 2.8)); types = ["Multifamily", "Office", "All types"]
    for k, m in enumerate(mp.values()):
        s = S[S.method == m].set_index("type").reindex(types); xx = np.arange(3) + (k - 1) * 0.22
        ax.errorbar(xx, s.value, yerr=[s.value - s.lo, s.hi - s.value], fmt="o", ms=4, capsize=2, label=m)
    ax.set_xticks(range(3), types); ax.set_ylabel("t* = I/L at which P(over next year) = 10 %"); ax.legend(fontsize=6)
    ax.set_title("Exploratory (LL84 CY2015–17), 2024–29 limits, 1-year rule", fontsize=7); fig.tight_layout(); save(fig, "F5_safety_margin")
    tab(S[["type", "method", "value", "lo", "hi", "n_bldg"]].round(3), "F5_safety_margin_data", "F5 data from P2/figs_explore/fig3_tstar_by_type.csv (t*_obs bootstrap; t*_M0 from P1/rules_seen.csv). Exploratory.")


# ------------------------------------------------------------------ F6 DOF so với khối tư nhân cùng ngưỡng giả định
def f6():
    F = rd("P2/dof_flips.csv"); F = F[F["lớp"].isin(["toàn phân phối"]) & ~F["khúc"].str.contains("độ nhạy")]
    F["set"] = np.where(F["nguồn"].str.startswith("DOF"), "City-owned " + F["khúc"].str[:7], "Private LL84 2015–17")
    met = [("D1", "status flips per pair (%)"), ("H6dof_P_duoi_khi_tren", "P(below | above) (%)"), ("P_tren_khi_duoi", "P(above | below) (%)")]
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.6)); sets = ["City-owned 2017–19", "City-owned 2023–25", "Private LL84 2015–17"]
    for ax, (m, lab) in zip(axs, met):
        s = F[F["đại lượng"] == m].set_index("set").reindex(sets)
        ax.bar(range(3), s.value, yerr=[s.value - s.lo, s.hi - s.value], color=[ORANGE, ORANGE, BLUE], capsize=2); ax.set_xticks(range(3), ["City\n2017–19", "City\n2023–25", "Private\n2015–17"]); ax.set_title(lab, fontsize=7)
    fig.suptitle("Pre-specified descriptive analysis: status relative to a hypothetical p85 threshold (not an LL97 limit); city panels drop pairs touching 2020–22", fontsize=7)
    fig.tight_layout(); save(fig, "F6_dof_vs_private")
    out = F[["set", "đại lượng", "value", "lo", "hi", "n_bldg"]].rename(columns={"đại lượng": "metric"}).round(2); tab(out, "F6_dof_vs_private_data", "F6 data from P2/dof_flips.csv (full layer). Pre-registered fallback, hypothetical p85 threshold.")


# ------------------------------------------------------------------ T1–T4
def t1():
    fc = rd("s0/filter_counts.csv")[["step", "n_all"]]; sc = rd("P1/scope_counts.csv"); sr = rd("P2/seen_reference.csv")
    rows = [{"item": f"Filter: {s}", "n": int(n)} for s, n in zip(fc.step, fc.n_all)]
    for _, r in sc[sc.section.isin(["lộ trình CBL CY2025", "tập tiền phạt 2024–29 (CP0)", "tập tiền phạt 2030–34 (CP0+CP1)", "kiểm"])].iterrows():
        rows.append({"item": f"{r.section} | {r['item']}", "n": int(r.n), "multifamily": r.n_multifamily, "office": r.n_office})
    for _, r in sr[sr.item.str.startswith("GFA p")].iterrows():
        rows.append({"item": f"{r['item']} (ft², GFA 2017)", "n": round(r.value, 1)})
    tab(pd.DataFrame(rows), "T1_panel", "T1 from s0/filter_counts.csv, P1/scope_counts.csv, P2/seen_reference.csv. Labels kept in source language where Vietnamese.")


def t2():
    M = rd("P1/metrics_seen.csv"); M = M[M["sub"].eq("tất cả") & M.layer.isin(["lớp lõi (bỏ a,c,e)", "toàn phân phối"])]
    keep = {"D1 tỉ lệ đổi trạng thái/cặp (thô)": "D1 status flips per pair (raw)", "D1 P(vượt năm sau khi đang đạt) (thô)": "P(over next | compliant)",
            "D1 P(đạt năm sau khi đang vượt) (thô)": "P(compliant next | over)", "D3 phần tiền phạt bất ngờ, quan sát (thô)": "D3obs surprise penalty share (observed)",
            "D3 phần tiền phạt bất ngờ (mô hình)": "D3 surprise share, model M0 (not a headline)"}
    M = M[M.metric.isin(keep)].copy(); M["quantity"] = M.metric.map(keep); M["layer_en"] = M.layer.map({"lớp lõi (bỏ a,c,e)": "core", "toàn phân phối": "full"})
    M["estimate [95% CI]"] = M.apply(lambda r: f"{r.value:.1f} [{r.lo:.1f}; {r.hi:.1f}]", axis=1)
    out = M.pivot_table(index="quantity", columns=["period", "layer_en"], values="estimate [95% CI]", aggfunc="first").reindex(list(keep.values()))
    out.columns = [f"{p} {l}" for p, l in out.columns]; out = out.reset_index()
    n = M.groupby(["period", "layer_en"]).n_bldg.first(); out.loc[len(out)] = ["n buildings"] + [str(int(n[(p, l)])) for p, l in [(cc.split(" ")[0], cc.split(" ")[1]) for cc in out.columns[1:]]]
    tab(out, "T2_main_quantities", "T2 from P1/metrics_seen.csv (2,000 building bootstraps, seed 20261203). Exploratory.")


def t3():
    M = rd("P1/metrics_seen.csv"); M = M[M["sub"].eq("tất cả") & M.metric.isin(["D1 tỉ lệ đổi trạng thái/cặp (thô)", "D3 phần tiền phạt bất ngờ, quan sát (thô)", "D1 P(đạt năm sau khi đang vượt) (thô)"])]
    rows = []
    for _, r in M.iterrows():
        rows.append({"variant": {"lớp lõi (bỏ a,c,e)": "core (drop a, c, e)", "toàn phân phối": "full distribution", "chỉ nhiên liệu tự tải (điện+gas)": "electricity + gas only"}[r.layer],
                     "period": r.period, "quantity": {"D1 tỉ lệ đổi trạng thái/cặp (thô)": "D1", "D3 phần tiền phạt bất ngờ, quan sát (thô)": "D3obs", "D1 P(đạt năm sau khi đang vượt) (thô)": "P(compliant next | over)"}[r.metric],
                     "estimate [95% CI]": f"{r.value:.1f} [{r.lo:.1f}; {r.hi:.1f}]", "n": int(r.n_bldg), "source": "P1/metrics_seen.csv"})
    S = rd("P2/dryrun_seen/secondary.csv"); S = S[S["mục"].str.startswith("§2") & S["đại lượng"].isin(["D1", "D3obs", "H6_P_dat_khi_vuot"])]
    for _, r in S.iterrows():
        rows.append({"variant": f"compliance pathway {r['nhóm'].replace('Art. 321', 'Article 321')} (core, > 50k ft²)", "period": "2024–29 limits", "quantity": {"D1": "D1", "D3obs": "D3obs", "H6_P_dat_khi_vuot": "P(compliant next | over)"}[r["đại lượng"]],
                     "estimate [95% CI]": f"{float(r.value):.1f} [{float(r.lo):.1f}; {float(r.hi):.1f}]", "n": int(r.n_bldg), "source": "P2/dryrun_seen/secondary.csv (locked run_h1_h6.py, --set seen)"})
    tab(pd.DataFrame(rows), "T3_sensitivity", "T3: layers from P1/metrics_seen.csv; pathways from P2/dryrun_seen/secondary.csv. Exploratory.")


def t4():
    h = hashlib.sha256((TOP / "P2" / "PREREG_P2_N09.md").read_bytes()).hexdigest(); assert h.startswith("962b5b7a") and h.endswith("cb052"), h
    rows = [("H1", "Raw status-flip rate D1, core layer, CP0, 2024–29 limits", "≥ 3 % per pair and lower 95 % bound > 1.5 %"),
            ("H2", "Observed surprise penalty share D3obs, core layer", "≥ 3 % in at least one compliance period (threshold set after seeing the exploratory 6.1 %)"),
            ("H3a", "Out-of-sample calibration of model M0 (fitted on 2015–17)", "|mean predicted − observed flip rate| ≤ 2 percentage points in every validation pair"),
            ("H3b", "D3obs inside the 5–95 % range simulated from M0", "pass/fail; failure expected for 2024–29 (pre-stated)"),
            ("H4", "2-year averaging vs 1-year rule, core, 2024–29, review 2023→2024", "D3obs reduced ≥ 30 % (relative) and total penalty within ±10 %"),
            ("H5", "Safety margin t*_obs (multifamily, core, α = 10 %): next-year exceedance in band [t* − 0.03, t*]", "≤ 10 % pass; 10–15 % partial; > 15 % fail"),
            ("H6", "P(compliant next year | over limit), raw, core, CP0, 2024–29", "≥ 15 % and lower 95 % bound > 10 %")]
    out = pd.DataFrame(rows, columns=["hypothesis", "statement", "threshold"]); out["status"] = "pre-registered, not yet tested (CY2022–24 not accessible)"
    out["prereg"] = f"P2/PREREG_P2_N09.md, SHA-256 {h}, frozen 2026-12-03 10:25:39 +07:00"
    tab(out, "T4_hypotheses", "T4 paraphrases P2/PREREG_P2_N09.md §5 in English; verbatim Vietnamese text in manuscript appendix.")


if __name__ == "__main__":
    D = c.build()
    f1(); f2(D); f3(D); f4(); f5(); f6(); t1(); t2(); t3(); t4()
    print("ok:", sorted(p.name for p in FIG.glob("*.png")), sorted(p.name for p in TAB.glob("*.csv")))
