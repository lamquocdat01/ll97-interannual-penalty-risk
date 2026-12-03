"""N09 P4fix G5 — dựng lại gói nộp P4/submission/ từ P4/MANUSCRIPT_N09_v2.md (một lệnh: python P4/code/build_package_v2.py).
Thay build_package.py (v1). Kho mã CHƯA CÓ → mọi chỗ ghi "will be released at". E-mail đọc từ AUTHOR_INFO_N01.md, không in ra.
Ra: manuscript.docx, highlights.docx, title_page.docx, cover_letter.docx, declarations.md, figures/, SHA256SUMS.txt."""
import re, shutil, subprocess, hashlib
from pathlib import Path

P4 = Path(__file__).resolve().parents[1]; TOP = P4.parent; NEW = TOP.parents[1]
SUB = P4 / "submission"; FIGD = SUB / "figures"; BUILD = P4 / "src" / "pkg"
for d in (SUB, FIGD, BUILD): d.mkdir(parents=True, exist_ok=True)
info = (NEW / "02 Working" / "N01_MV-savings-coverage-audit" / "P3" / "AUTHOR_INFO_N01.md").read_text(encoding="utf-8")
EMAIL = sorted(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", info)))[0]
GH = re.search(r"https://github\.com/([\w-]+)/", info).group(1)
REPO = f"https://github.com/{GH}/ll97-interannual-penalty-risk"
TITLE = "Compliant this year, fined the next: interannual variability and penalty risk under New York City's Local Law 97"
SUBT = "Exploratory evidence from 2015–2017 benchmarking data"
AFF = "FPT School of Business and Technology (FSB), FPT University, Ho Chi Minh City, Vietnam"
DATE = "3 December 2026"

m = (P4 / "MANUSCRIPT_N09_v2.md").read_text(encoding="utf-8")
assert "[TODO" not in m and "<user>" not in m and REPO in m

figs = ["F1_data_and_evidence", "F2_transition_matrix", "F3_ratio_distribution", "F4_rule_designs", "F5_safety_margin", "F6_dof_vs_private"]
for i, f in enumerate(figs):
    for ext in ("png", "pdf"):
        shutil.copy2(TOP / "P3" / "figs" / f"{f}.{ext}", FIGD / f"Fig{i+1}_{f[3:]}.{ext}")
cap = m[m.index("## Figure captions"):m.index("## Appendix A")]
caps = [l for l in cap.splitlines() if l.startswith("**Fig.")]
emb = "## Figures\n\n" + "\n\n".join(f"![{c.replace('**', '')}](figures/Fig{i+1}_{figs[i][3:]}.png){{width=16cm}}" for i, c in enumerate(caps)) + "\n\n"
m2 = m.replace(cap, cap + "\n" + emb)
(BUILD / "manuscript.md").write_text(m2, encoding="utf-8")

hl = [l[2:] for l in m[m.index("## Highlights"):m.index("## Abstract")].splitlines() if l.startswith("- ")]
(BUILD / "highlights.md").write_text("# Highlights\n\n" + "\n".join("- " + h for h in hl) + "\n", encoding="utf-8")

(BUILD / "title_page.md").write_text(f"""# Title page

**Title:** {TITLE}

**Subtitle:** {SUBT}

**Article type:** Research Note

**Author:** Dat Lam Quoc

**Affiliation:** {AFF}

**ORCID:** 0009-0004-5432-9343

**Corresponding author:** Dat Lam Quoc, {AFF}. E-mail: {EMAIL}

**Number of authors:** 1
""", encoding="utf-8")

(BUILD / "cover_letter.md").write_text(f"""{DATE}

Dear Editors,

I submit the manuscript "{TITLE}: {SUBT}" for consideration as a **Research Note** in *Energy Policy*.

Building performance standards now attach financial penalties to a single year of self-reported energy use; New York City's Local Law 97 is the largest example. The manuscript asks a policy question that, to my knowledge, has not been quantified: how often would buildings switch between compliant and non-compliant from one year to the next, who would pay the resulting surprise penalties, and how would alternative assessment rules change that? Applying the city's 2024–2029 limits to public benchmarking reports for 2015–2017, I find that about 8 % of 2,135 large buildings on the main compliance pathway would have changed status between consecutive years. The surprise share of penalties was higher for smaller buildings. In the one review the data allow, a two-year averaging rule lowered the surprise share at nearly unchanged total penalties, whereas tolerance bands mainly reduced penalties across the board; the costs of averaging are discussed. The paper ends with a self-contained Conclusion and Policy Implications section.

I state the main limitation plainly. The building-level fuel data used are for calendar years 2015–2017, before the law was enacted, and in that sample more buildings were over the limit than in 2024. Every result on these data is therefore labelled exploratory, the rates are not extrapolated to the compliance period, and the paper does not offer a tested recommendation. Six hypotheses for 2022–2024 data were written down and hashed (SHA-256) before any test data were obtained; they are given in translation in Appendix A, with a locked analysis script. A pre-specified descriptive analysis of city-owned buildings, including 2023–2025, is reported in full, including results that differ from the private panel.

The manuscript is within the Research Note limit of 4,500 words. It has not been published and is not under consideration elsewhere. Code, derived tables and the analysis plan will be released at {REPO}; source data are public. There are no competing interests and no specific funding.

As corresponding author I use a personal e-mail address; my identity and affiliation can be verified through my ORCID record (0009-0004-5432-9343).

Sincerely,

Dat Lam Quoc
{AFF}
ORCID 0009-0004-5432-9343 · {EMAIL}
""", encoding="utf-8")

def sec(name):
    a = m.index(f"## {name}"); b = m.index("\n## ", a + 3); return m[a:b].split("\n", 1)[1].strip()
(SUB / "declarations.md").write_text(f"""# Declarations — {TITLE}

## Declaration of competing interest
{sec("Declaration of competing interest")}

## Funding
{sec("Funding")}

## CRediT authorship contribution statement
{sec("CRediT authorship contribution statement")}

## Data availability (Option C)
Source data are public and are not redistributed: NYC LL84 disclosure files CY2015–2017; LL97 Covered Buildings List CY2025; NYC Department of Finance annual municipal benchmarking reports; NOAA Global Summary of the Month, station USW00094728 (doi:10.7289/V5QV3JJ5). Code, derived tables, the frozen analysis plan (SHA-256 962b5b7a056b38f179e1d7ea6461ee0c25bc761314be68dee091c7aaf30cb052) and the locked H1–H6 script will be released at {REPO}.

## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process
{sec("Declaration of generative AI and AI-assisted technologies in the manuscript preparation process")}
""", encoding="utf-8")

for n in ("manuscript", "highlights", "title_page", "cover_letter"):
    subprocess.run(["pandoc", str(BUILD / f"{n}.md"), "-o", str(SUB / f"{n}.docx"), "--resource-path", str(SUB), "-f", "markdown+pipe_tables"], check=True, cwd=SUB)

files = sorted(p for p in SUB.rglob("*") if p.is_file() and p.name not in ("SHA256SUMS.txt",))
with open(SUB / "SHA256SUMS.txt", "w", encoding="utf-8", newline="\n") as fh:
    for p in files: fh.write(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(SUB).as_posix()}\n")
print("ok:", len(files), "files hashed")
