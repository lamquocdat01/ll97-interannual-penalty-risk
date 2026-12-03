"""N09 P4fix — dựng P4/MANUSCRIPT_N09_v2.md từ P4/src/manuscript_v2_src.md (chép từ build_v1.py, thêm bảng từng cặp năm, bảng tứ phân vị S8).
Điền: highlights, bảng T2 và T5 (từ P3/tables, không số mới), bảng A1 (bản dịch H1–H6), e-mail tác giả (đọc từ AUTHOR_INFO_N01.md, không in).
In: số từ phần chính, số từ abstract, số ký tự từng highlight, nhãn [TODO …], kiểm từ cấm và chữ tiếng Việt ngoài chỗ cho phép."""
import re, hashlib
from pathlib import Path
import pandas as pd

P4 = Path(__file__).resolve().parents[1]; TOP = P4.parent; NEW = TOP.parents[1]
src = (P4 / "src" / "manuscript_v2_src.md").read_text(encoding="utf-8")
assert hashlib.sha256((TOP / "P2" / "PREREG_P2_N09.md").read_bytes()).hexdigest() == "962b5b7a056b38f179e1d7ea6461ee0c25bc761314be68dee091c7aaf30cb052"

HL = ["Had 2024–29 LL97 limits applied in 2015–17, ~8 % of buildings would flip yearly.",
      "Over-limit buildings below the limit next year: 31 % and 21 % in two year pairs.",
      "Smaller buildings: 11–15 % of their penalties were surprises vs 3 % for the largest.",
      "In one review, two-year averaging cut the surprise share from 7.9 % to 2.8 %.",
      "City buildings 2023–25: 15 % above a test threshold fell back below a year later."]

def md(df):
    return "\n".join(["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)])

BP = pd.read_csv(P4 / "tables_fix" / "by_pair.csv"); M = pd.read_csv(TOP / "P1/metrics_seen.csv", comment="#")
fmt = lambda v, lo, hi: f"{v:.1f} [{lo:.1f}; {hi:.1f}]"
MET = [("D1", "D1 tỉ lệ đổi trạng thái/cặp (thô)", "D1 status changes per pair"), ("P_vuot_khi_dat", "D1 P(vượt năm sau khi đang đạt) (thô)", "P(over next \| compliant)"),
       ("H6_P_dat_khi_vuot", "D1 P(đạt năm sau khi đang vượt) (thô)", "P(compliant next \| over)"), ("D3obs", "D3 phần tiền phạt bất ngờ, quan sát (thô)", "D3obs surprise penalty share")]
def pooled(per, layer, m):
    r = M[(M.period == per) & (M.layer == layer) & (M["sub"] == "tất cả") & (M.metric == m)].iloc[0]; return fmt(r.value, r.lo, r.hi), int(r.n_bldg)
def pair(per, layer, k, p):
    r = BP[(BP.period == per) & (BP.layer == layer) & (BP.pair == p) & (BP.metric == k)].iloc[0]; return fmt(r.value, r.lo, r.hi)
CORE, FULL = "lớp lõi (bỏ a,c,e)", "toàn phân phối"
T2rows = []
for k, m, lab in MET:
    T2rows.append([lab, pooled("2024–29", CORE, m)[0], pair("2024–29", CORE, k, "2015→2016"), pair("2024–29", CORE, k, "2016→2017"), pooled("2024–29", FULL, m)[0], pooled("2030–34", CORE, m)[0]])
T2rows.append(["D3 model M0 (not a headline)", pooled("2024–29", CORE, "D3 phần tiền phạt bất ngờ (mô hình)")[0], "–", "–", pooled("2024–29", FULL, "D3 phần tiền phạt bất ngờ (mô hình)")[0], pooled("2030–34", CORE, "D3 phần tiền phạt bất ngờ (mô hình)")[0]])
T2rows.append(["Buildings (n)", "2,135", "2,135", "2,135", "2,258", "2,892"])
t2 = pd.DataFrame(T2rows, columns=["Quantity", "2024–2029 limits, core CP0, pooled", "core CP0, 2015→2016", "core CP0, 2016→2017", "full CP0, pooled", "2030–2034 limits, core CP0+CP1, pooled"])
Q = pd.read_csv(P4 / "tables_fix" / "surprise_by_quartile.csv")
qrows = []
for qn in ("Q1", "Q2", "Q3", "Q4"):
    g = lambda k: Q[(Q.quartile == qn) & (Q.quantity == k)].iloc[0]
    rng = g("share_of_buildings").gfa_range_ft2
    qrows.append([qn, rng, f"{g('share_of_buildings').value:.1f}", fmt(g("D3obs_within_quartile").value, g("D3obs_within_quartile").lo, g("D3obs_within_quartile").hi),
                  fmt(g("share_of_all_penalty").value, g("share_of_all_penalty").lo, g("share_of_all_penalty").hi), fmt(g("share_of_surprise_penalty").value, g("share_of_surprise_penalty").lo, g("share_of_surprise_penalty").hi)])
t3q = pd.DataFrame(qrows, columns=["Quartile", "GFA 2017 (ft²)", "Share of buildings (%)", "Surprise share of the quartile's own penalties (%)", "Share of all penalties (%)", "Share of all surprise penalties (%)"])
t3 = pd.read_csv(TOP / "P3/tables/T3_sensitivity.csv")
t3["variant"] = t3["variant"].str.replace(" (core, > 50k ft²)", "", regex=False).str.replace("compliance pathway ", "pathway ", regex=False)
t3["period"] = t3["period"].str.replace(" limits", "", regex=False)
t5 = t3.pivot_table(index=["variant", "period", "n"], columns="quantity", values="estimate [95% CI]", aggfunc="first").reset_index()
t5 = t5[["variant", "period", "n", "D1", "P(compliant next | over)", "D3obs"]]
t5.columns = ["Variant", "Limits", "n", "D1", "P(compliant next | over)", "D3obs"]
t5["n"] = t5["n"].map(lambda v: f"{int(v):,}")
t5["Limits"] = t5["Limits"].str.replace("–", "–20", regex=False)
order = ["core (drop a, c, e)", "full distribution", "electricity + gas only", "pathway CP0", "pathway CP0+CP1", "pathway Article 321", "pathway CP2"]
t5["_o"] = t5["Variant"].map(order.index); t5 = t5.sort_values(["Limits", "_o"]).drop(columns="_o")
t5["P(compliant next | over)"] = t5["P(compliant next | over)"]
t5md = md(t5).replace("P(compliant next | over)", "P(compliant next \\| over)")

H = [("#", "Quantity", "\"Pass\" threshold", "Exploratory 2015–17 value (not used for tuning)", "Rationale for the threshold"),
("H1", "Raw D1, core layer, CP0, 2024–29 period: % of buildings changing status per pair", "**≥ 3 %**, lower bound of the 95 % CI > 1.5 %", "7.6 [6.7; 8.5]",
 "3 % of the roughly 14,500 CP0 buildings is about 400 buildings per year, i.e. of the order of the number of buildings actually over the limit in 2024 (470). Below that level, \"status change due to fluctuation\" is a marginal phenomenon. The threshold is about 40 % of the exploratory value"),
("H2", "**Core-layer D3obs** (observed surprise penalty share)", "**≥ 3 % in at least one period**", "6.1 [4.1; 9.1] (2024–29); 2.1 [1.6; 2.7] (2030–34)",
 "3 % is the level at which a budget contingency can no longer be ignored. **The threshold was set after seeing the exploratory value 6.1 % [4.1; 9.1]; D3obs is reported as an estimate with CI, not only as pass/fail**"),
("H3a", "Out-of-sample calibration of M0 (estimated on 2015–17, forecasting the test pairs): mean deviation p_i − actual status-change frequency (common trend removed)", "\\|deviation\\| ≤ 2 percentage points in every main pair", "+0.9 / −0.7 (period 1); −0.1 / −1.2 (period 2)",
 "Keeps the G1 threshold. 2 percentage points is about 25 % of the status-change frequency"),
("H3b", "Check of M0's D3 forecast: D3obs lies within the 5–95 % simulated range", "Pass / fail", "**Fails in period 1** (D3obs below p5)",
 "Expected **failure** in period 1 is stated in advance. If it fails, model D3 is **not** reported as a headline number"),
("H4", "2-year-average rule vs 1-year rule, core layer, 2024–29 period (transition between two consecutive reviews, 2023 → 2024 on 2022–24)", "D3obs reduced by **≥ 30 % (relative)** and total penalty changes by ≤ ±10 %", "D3obs 7.9 → 2.8 (−64 %); total penalty 0.96",
 "30 % is a rule change worth discussing. The threshold is about half of the reduction already seen"),
("H5", "Safety margin, multifamily, 1-year rule, α = 10 %, core layer, estimated on 2015–17. **Conclusion based on t*_obs**; the t* of M0 (with common shock β = 1.0) is checked in parallel. On the test set, multifamily buildings with I_t/L ∈ [t − 0.03; t] (t = t*_obs or t*_M0)",
 "Observed P(over next year) **≤ 10 %** (pass); 10–15 % (partial pass); > 15 % (fail)", "t*_obs = 0.902 [0.882; 0.938]; t*_M0 (β = 1.0) = 0.816",
 "This is exactly the promise of a safety margin. Band **± 0.03, fixed**; if the band has < 100 observations (building × pair), widen it to **0.05** (stated in advance)"),
("**H6** (new, B1)", "**P(compliant next year ∣ currently over)**, raw, core layer, CP0, 2024–29 period; P(over next year ∣ currently compliant) reported alongside", "**≥ 15 %**, lower bound of the 95 % CI > 10 %",
 "26.2 [22.8; 29.8] (P1 metrics_seen.csv, raw core D1; with P(over ∣ compliant) = 3.9 [3.2; 4.5])",
 "From 15 % upward, roughly one in seven violating buildings ceases to be in violation by itself. That level is enough to bias policy-impact evaluations based on the \"initial compliance gap\". Note: CP1 cites 24.7 %, which is the number from the calibration version (detrended target, full distribution), not the H6 definition")]
htab = "\n".join(["| " + " | ".join(H[0]) + " |", "|---|---|---|---|---|"] + ["| " + " | ".join(r) + " |" for r in H[1:]])

info = (NEW / "02 Working" / "N01_MV-savings-coverage-audit" / "P3" / "AUTHOR_INFO_N01.md").read_text(encoding="utf-8")
mails = re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", info); assert len(set(mails)) == 1

v1src = (P4 / "src" / "manuscript_v1_src.md").read_text(encoding="utf-8")
refs = v1src[v1src.index("## References"):v1src.index("## Tables")].rstrip() + "\n"
old22 = [l for l in refs.splitlines() if l.startswith("[22]")][0]
refs = refs.replace(old22, "[22] Lawrimore J, Ray R, Applequist S, Korzeniewski B, Menne MJ. Global Summary of the Month (GSOM), Version 1 (station USW00094728, New York Central Park). NOAA National Centers for Environmental Information, 2016. https://doi.org/10.7289/V5QV3JJ5 (data accessed 3 December 2026)")
table1 = v1src[v1src.index("**Table 1.**"):v1src.index("**Table 2.**")].rstrip()
htab = (htab.replace("Keeps the G1 threshold.", "Keeps the threshold [of the author's earlier model-selection criterion].")
            .replace("**H6** (new, B1)", "**H6** (new [added at an internal review])")
            .replace("Note: CP1 cites 24.7 %", "Note: [an earlier internal decision note] cites 24.7 %"))
REPO = "https://github.com/" + re.search(r"https://github\.com/([\w-]+)/", info).group(1) + "/ll97-interannual-penalty-risk"
out = (src.replace("{{HIGHLIGHTS}}", "\n".join("- " + h for h in HL)).replace("{{T2}}", md(t2)).replace("{{T3Q}}", md(t3q))
       .replace("{{T5}}", t5md).replace("{{H_TABLE}}", htab).replace("{{EMAIL}}", mails[0]).replace("{{REFS}}", refs).replace("{{TABLE1}}", table1).replace("{{REPO}}", REPO))
assert "{{" not in out
(P4 / "MANUSCRIPT_N09_v2.md").write_text(out, encoding="utf-8")

W = lambda t: len(re.findall(r"[A-Za-z0-9][\w'’.\-–/]*", t))
body = out[out.index("## 1. Introduction"):out.index("## Data and code availability")]
body_txt = "\n".join(l for l in body.splitlines() if not l.startswith("|"))  # bỏ dòng bảng
ab = out[out.index("## Abstract"):out.index("**Keywords")].split("\n", 1)[1]
kw = out[out.index("**Keywords:**"):].split("\n", 1)[0].split("**")[2].strip().split("; ")
rows = [("abstract_words", W(ab)), ("body_words_excl_tables", W(body_txt)), ("keywords", len(kw))] + [(f"highlight_{i+1}_chars", len(h)) for i, h in enumerate(HL)]
pd.DataFrame(rows, columns=["item", "value"]).to_csv(P4 / "counts_v2.csv", index=False)
for r in rows: print(*r)
print("keywords with and/of:", [k for k in kw if re.search(r"\b(and|of)\b", k)])
print("TODO:", re.findall(r"\[TODO[^\]]*\]", out))
for w in ("without any retrofit", "without intervention", "unaided", "on their own", "without any change in the building", "nothing is retrofitted", "http 403", "should plan", "removed most", "more directly and transparently", "similar status-change", "test set of 1,031", "carried most", "per square metre", "0.787"):
    print("R1", w, out.lower().count(w))
pre = out[:out.index("## Appendix A")]
print("validate/confirm/predict in main text:", [m.group(0) for m in re.finditer(r"\w*(validat|confirm|predict)\w*", pre, re.I)])
appA = out[out.index("## Appendix A"):out.index("## Appendix B")]
viet = re.findall(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]\w*", out.replace(appA, ""), re.I)
print("Vietnamese chars outside Appendix A:", viet[:10])
