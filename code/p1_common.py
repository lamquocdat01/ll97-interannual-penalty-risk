"""N09 P1 — phần dùng chung (THĂM DÒ trên tập đã nhìn CY2015–17). Không sửa mã cũ: chỉ import p0_pilot (load, classify).
Bảng toà `D` (index = BBL) gồm: cột của p0_pilot.load(), lớp ca cực trị P0, lộ trình CBL CY2025, giới hạn theo diện tích từng loại (L_mix_*),
cờ nhiên liệu tự tải (auto_eg: chỉ điện + gas; auto_egs: điện + gas + steam)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); import p0_pilot as pp

ROOT = Path(r"D:\NEW60"); TOP = ROOT / "02 Working" / "N09_LL97-compliance-interannual-uncertainty"; P1 = TOP / "P1"; FIG = P1 / "figs"
SEED = 20261203; NBOOT = 2000; PEN = 268.0; Y = [2015, 2016, 2017]; PER = ("p1", "p2")
PERNAME = {"p1": "2024–29", "p2": "2030–34"}
MANUAL = ["oil1", "oil2", "oil4", "diesel", "propane"]          # nhiên liệu nhập tay (DOB Art. 320 Guide tr. 65)
HEAD = "THĂM DÒ trên tập ĐÃ NHÌN (NYC LL84 CY2015–2017, panel S0). Không phải kết quả của bài; chỉ để thiết kế P2."
CBLCOL = {"CP0": "CP0: Article 320 beginning 2024", "CP1": "CP1: Article 320 beginning 2026", "CP2": "CP2: Article 320 beginning 2035",
          "A321": "CP3: Article 321 One-Time Compliance", "CP4": "CP4: City Portfolio Reductions"}


def cbl_path():
    C = pd.read_excel(ROOT / "_data" / "N09" / "raw" / "cbl_cy25.xlsx", sheet_name="LL97 CBL", dtype=str)
    C.columns = [c.replace("\n", " ") for c in C.columns]; C["BBL"] = C.BBL.str.strip().str.replace(r"\.0$", "", regex=True)
    path = pd.Series("khác", index=C.index)
    for k in ("CP4", "CP2", "CP1", "A321", "CP0"):          # ưu tiên CP0 > A321 > CP1 > CP2 > CP4 (như P0)
        path[C[CBLCOL[k]].fillna("").str.strip().str.upper().eq("X")] = k
    return pd.Series(path.values, index=C.BBL).groupby(level=0).first()


def mixed_limits(bbls):
    """Giới hạn theo 1 RCNY §103-14(d)(2)(ii): Σ hệ số_loại × GFA_loại. Dùng 3 loại sử dụng lớn nhất (CY2017, cột thật của LL84);
    diện tích còn lại và loại không có trong bảng gán hệ số của loại lớn nhất khớp bảng. Trả L_mix_p1, L_mix_p2, n_uses, n_listed."""
    L = pd.read_csv(TOP / "s0" / "limits_espm.csv", index_col=0)
    d = pd.read_parquet(ROOT / "_data" / "N09" / "raw_parquet" / "CY2017.parquet"); d.columns = [c.replace("\ufffd", "²") for c in d.columns]
    d["bbl"] = d["BBL - 10 digits"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    d = d[d.bbl.isin(set(bbls))].drop_duplicates("bbl").set_index("bbl")
    cols = [("Largest Property Use Type", "Largest Property Use Type - Gross Floor Area (ft²)"),
            ("2nd Largest Property Use Type", "2nd Largest Property Use - Gross Floor Area (ft²)"),
            ("3rd Largest Property Use Type", "3rd Largest Property Use Type - Gross Floor Area (ft²)")]
    gfa = pd.to_numeric(d["Self-Reported Gross Floor Area (ft²)"], errors="coerce")
    out = {}
    for p in PER:
        num = pd.Series(0.0, index=d.index); area = pd.Series(0.0, index=d.index); first = pd.Series(np.nan, index=d.index)
        for t, a in cols:
            ty = d[t].astype(str).str.strip(); ar = pd.to_numeric(d[a], errors="coerce").fillna(0)
            f = ty.map(L[f"L_{p}"]); first = first.fillna(f)
            ok = f.notna() & (ar > 0); num += np.where(ok, f * ar, 0); area += np.where(ok, ar, 0)
        rest = (gfa - area).clip(lower=0).fillna(0)
        out[f"L_mix_{p}"] = (num + first * rest) / (area + rest)
    n_uses = sum((pd.to_numeric(d[a], errors="coerce").fillna(0) > 0).astype(int) for _, a in cols)
    n_list = d["List of All Property Use Types at Property"].astype(str).str.count(",") + 1
    return pd.DataFrame({**out, "n_uses_top3": n_uses, "n_uses_list": n_list}, index=d.index)


def build():
    D = pp.load(); assert len(D) == 4398, len(D)
    tc = pp.classify(D); D["tail_class"] = tc["class"]; D["core"] = ~D.tail_class.isin(["a", "c", "e"])
    D["path"] = D.index.map(cbl_path()).fillna("không có")
    D = D.join(mixed_limits(D.index))
    for p in PER:
        D[f"L_mix_{p}"] = D[f"L_mix_{p}"].fillna(D[f"L_{p}"])
    man = sum(D[[f"{f}_{y}" for y in Y]].sum(axis=1) for f in MANUAL)
    D["auto_egs"] = man.eq(0); D["auto_eg"] = D.auto_egs & D[[f"steam_{y}" for y in Y]].sum(axis=1).eq(0)
    D["in_p1"] = D.path.eq("CP0"); D["in_p2"] = D.path.isin(["CP0", "CP1"])
    return D


LAYERS = {"toàn phân phối": lambda D: np.ones(len(D), bool), "lớp lõi (bỏ a,c,e)": lambda D: D.core.to_numpy(),
          "chỉ nhiên liệu tự tải (điện+gas)": lambda D: D.auto_eg.to_numpy()}


def detr(D, per, a, b):
    """log tỉ số I_b/I_a đã trừ trung vị theo nhóm loại toà (như S0). Trả (log r đã bỏ xu hướng, trung vị theo dòng)."""
    lr = np.log(D[f"I_{per}_{b}"].to_numpy() / D[f"I_{per}_{a}"].to_numpy())
    med = pd.Series(lr).groupby(D.grp.to_numpy()).transform("median").to_numpy()
    return lr - med, med


def exceed_stats(R, c):
    """R: mẫu tỉ số đã sắp xếp; c: ngưỡng tỉ số L/I. Trả P(R > c), E[(R − c)+]."""
    n = len(R); k = np.searchsorted(R, c, side="right"); cs = np.concatenate([[0.0], np.cumsum(R)])
    tail_sum = cs[-1] - cs[k]; cnt = n - k
    return cnt / n, (tail_sum - c * cnt) / n


def boot_rows(fn, D, nboot=NBOOT, seed=SEED):
    """fn(D) -> dict số. Bootstrap theo toà; trả dict điểm + _lo/_hi."""
    pt = fn(D); rng = np.random.default_rng(seed); B = []
    for _ in range(nboot):
        B.append(fn(D.iloc[rng.integers(0, len(D), len(D))]))
    B = pd.DataFrame(B); row = dict(pt)
    for k in pt:
        row[k + "_lo"], row[k + "_hi"] = np.nanquantile(B[k].astype(float), [0.025, 0.975])
    return row
