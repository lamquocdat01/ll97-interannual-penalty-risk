"""N09 P2b — MỘT LỆNH cho H1–H6 theo P2/PREREG_P2_N09.md (đóng băng, SHA-256 962b5b7a…cb052).
  python run_h1_h6.py --set seen   # CHẠY THỬ trên CY2015–17 (đã nhìn) → P2/dryrun_seen/
  python run_h1_h6.py --set main   # tập xác nhận chính CY2022–24 → P2/main/
  python run_h1_h6.py --set near   # tập phụ CY2018–19 → P2/near/
Đường dữ liệu chung cho mọi tập: ánh xạ cột theo vai trò (ghi column_map.csv TRƯỚC khi tính) → bộ lọc toà ổn định (prereg §3, như S0)
→ CBL CY2025 → L_mix (3 loại lớn nhất, năm cuối khúc) → lớp lõi (bỏ a, c, e; P1 TAIL_RULES, áp trên khúc) → đại lượng.
M0 và các ngưỡng t* luôn ước trên tập đã nhìn CY2015–17 (dựng bằng cùng đường dữ liệu). Seed 20261203, bootstrap theo toà 2.000 lần.
Băm file này ghi ở P2/RUN_LOCK_N09.md; sửa sau khi thấy số tập chính = lệch prereg (P2/DEVIATIONS_N09.md)."""
import argparse, re, sys, json, hashlib, time
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent; TOP = HERE.parent; CODE = TOP / "code"; sys.path.insert(0, str(CODE))
import p1_common as c                      # hằng số, cbl_path, boot_rows
import p2_common as q                      # đường tần suất + PAV, t*_obs, obs_metrics
from p1_tail import classify_window
import p1_model as pm                      # predict / sample của M0
import p1_rules as pr                      # D1H (Δlog HDD 29 hiệu), BETA

ROOT = Path(r"D:\NEW60"); RAW = ROOT / "_data" / "N09" / "raw"; RP = ROOT / "_data" / "N09" / "raw_parquet"; RAW_DIR = RAW
SEED, NBOOT, PEN = 20261203, 2000, 268.0
KBTU_PER_KWH = 3.412
COEF = {"p1": dict(elec=0.000288962, gas=0.00005311, oil2=0.00007421, oil4=0.00007529, steam=0.00004493, diesel=0.00007421, oil1=0.00007350, propane=0.00006425),
        "p2": dict(elec=0.000145, gas=0.00005311, oil2=0.00007421, oil4=0.00007529, steam=0.0000432, diesel=0.00007421, oil1=0.00007350, propane=0.00006425)}
FUELS = list(COEF["p1"]); NOCOEF = ["oil56", "dhw", "dcw"]; MANUAL = ["oil1", "oil2", "oil4", "diesel", "propane"]
PERNAME = {"p1": "2024–29", "p2": "2030–34"}
GFA_CUTS = [68220.75, 98616.5, 164640.0]            # prereg §5b (panel 2015–17)
SETS = {"seen": dict(years=[2015, 2016, 2017], out="dryrun_seen"), "main": dict(years=[2022, 2023, 2024], out="main"), "near": dict(years=[2018, 2019], out="near"),
        "csvtest": dict(years=[2015, 2016, 2017], out="selftest_csv")}     # tự kiểm đường CSV (CY2015–17 xuất ra CSV, tên cột kiểu Open Data mới)
LABEL = {"seen": "CHẠY THỬ, TẬP ĐÃ NHÌN, KHÔNG PHẢI KẾT QUẢ XÁC NHẬN", "main": "TẬP XÁC NHẬN CHÍNH CY2022–24", "near": "TẬP XÁC NHẬN PHỤ CY2018–19 (trước khi LL97 có hiệu lực)",
         "csvtest": "TỰ KIỂM ĐƯỜNG CSV TRÊN TẬP ĐÃ NHÌN, KHÔNG PHẢI KẾT QUẢ"}

# ---------------------------------------------------------------- 1. ánh xạ cột theo vai trò (tên đã chuẩn hoá)
def norm(s):
    s = str(s).replace("\ufffd", "").replace("Â", "").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9#&]+", " ", s)).strip()

ROLES = {   # vai trò: danh sách regex trên tên chuẩn hoá, thử theo thứ tự; (bắt buộc?)
    "bbl": ([r"^bbl 10 digits$", r"^nyc borough block and lot bbl$", r"^nyc borough block and lot bbl self reported$", r"^bbl$"], True),
    "pid": ([r"^property id$"], False),
    "ptype": ([r"^primary property type self selected$", r"^primary property type portfolio manager calculated$"], True),
    "use1": ([r"^largest property use type$"], True), "use1_gfa": ([r"^largest property use type gross floor area ft$"], True),
    "use2": ([r"^2nd largest property use type$"], True), "use2_gfa": ([r"^2nd largest property use( type)? gross floor area ft$"], True),
    "use3": ([r"^3rd largest property use type$"], True), "use3_gfa": ([r"^3rd largest property use( type)? gross floor area ft$"], True),
    "gfa": ([r"^self reported gross floor area ft$", r"^property gfa self reported ft$"], True),
    "elec_kwh": ([r"^electricity use grid purchase kwh$"], False), "elec_kbtu": ([r"^electricity use grid purchase kbtu$"], False),
    "gas": ([r"^natural gas use kbtu$"], True), "steam": ([r"^district steam use kbtu$"], True),
    "oil2": ([r"^fuel oil #2 use kbtu$"], True), "oil4": ([r"^fuel oil #4 use kbtu$"], True), "oil1": ([r"^fuel oil #1 use kbtu$"], False),
    "diesel": ([r"^diesel #2 use kbtu$"], False), "propane": ([r"^propane use kbtu$"], False),
    "oil56": ([r"^fuel oil #5 & 6 use kbtu$"], False), "dhw": ([r"^district hot water use kbtu$"], False), "dcw": ([r"^district chilled water use kbtu$"], False),
    "site_eui": ([r"^site eui kbtu ft$"], True), "coreported": ([r"^co reported bbl status$"], False),
}


def resolve(cols):
    nc = {norm(x): x for x in cols}; out = {}; miss = []
    for role, (pats, req) in ROLES.items():
        hit = None
        for p in pats:
            m = [k for k in nc if re.match(p, k)]
            if m:
                hit = nc[m[0]]; break
        out[role] = hit
        if hit is None and req:
            miss.append(role)
    if out["elec_kwh"] is None and out["elec_kbtu"] is None:
        miss.append("elec_kwh|elec_kbtu")
    return out, miss


def read_raw(set_, y):
    if set_ == "seen":
        return pd.read_parquet(RP / f"CY{y}.parquet")
    p = RAW_DIR / f"LL84_CY{y}.csv"
    try:
        return pd.read_csv(p, dtype=str, encoding="utf-8-sig", low_memory=False)
    except UnicodeDecodeError:
        return pd.read_csv(p, dtype=str, encoding="latin-1", low_memory=False)


def num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")


def std_year(d, y, cm):
    """Khung chuẩn một năm (như s0c_panel.load, chế độ strict)."""
    if cm["coreported"]:
        d = d[~d[cm["coreported"]].fillna("").astype(str).str.strip().eq("Secondary")]
    o = pd.DataFrame({"bbl": d[cm["bbl"]].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)})
    o["pid"] = d[cm["pid"]].astype(str).str.strip() if cm["pid"] else ""
    o["ptype"] = d[cm["ptype"]].astype(str).str.strip()
    for k in ("use1", "use2", "use3"):
        o[k] = d[cm[k]].astype(str).str.strip(); o[k + "_gfa"] = num(d[cm[k + "_gfa"]])
    o["gfa"] = num(d[cm["gfa"]]); o["site_eui"] = num(d[cm["site_eui"]])
    for f in FUELS[1:] + NOCOEF:
        o[f] = num(d[cm[f]]).fillna(0.0) if cm.get(f) else 0.0
    o["elec"] = num(d[cm["elec_kwh"]]).fillna(0.0) if cm["elec_kwh"] else num(d[cm["elec_kbtu"]]).fillna(0.0) / KBTU_PER_KWH
    o["year"] = y
    return o[o.bbl.str.fullmatch(r"[1-5]\d{9}")]


def limits():
    return pd.read_csv(TOP / "s0" / "limits_espm.csv", index_col=0)


# ---------------------------------------------------------------- 2. dựng panel toà ổn định cho một khúc
def build_panel(set_, years, gfa_tol=0.05, outdir=None):
    raws, cmaps, counts = {}, [], []
    for y in years:
        d = read_raw(set_, y); cm, miss = resolve(d.columns)
        for r, col in cm.items():
            cmaps.append({"year": y, "role": r, "column": col})
        if miss:
            if outdir:
                pd.DataFrame(cmaps).to_csv(outdir / "column_map.csv", index=False, encoding="utf-8")
            raise SystemExit(f"THIẾU CỘT năm {y}: {miss}. Chỉ sửa ROLES (ánh xạ cột), ghi DEVIATIONS, băm lại.")
        raws[y] = (d, cm)
    if outdir:
        pd.DataFrame(cmaps).to_csv(outdir / "column_map.csv", index=False, encoding="utf-8")       # ghi TRƯỚC khi tính
    long = pd.concat([std_year(d, y, cm) for y, (d, cm) in raws.items()], ignore_index=True)
    dupflag = set()                                       # cờ (e): BBL trùng hoặc Property Id trùng trong file thô
    for y, (d, cm) in raws.items():
        b = d[cm["bbl"]].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
        dupflag |= set(b[b.duplicated(keep=False)])
        if cm["pid"]:
            dupflag |= set(b[d[cm["pid"]].astype(str).duplicated(keep=False)])
    qn = long.groupby(["year", "ptype"]).site_eui.quantile([0.01, 0.99]).unstack(); qn.columns = ["eui_p1", "eui_p99"]
    long = long.join(qn, on=["year", "ptype"])
    for p in COEF:
        long[f"E_{p}"] = sum(long[f] * cc for f, cc in COEF[p].items())
    rec = lambda s, ids: counts.append({"bước": s, "n_bbl": len(ids)})
    ids = set.intersection(*[set(long.loc[long.year == y, "bbl"]) for y in years]); rec("1 có mặt đủ năm", ids)
    ids -= set(long.loc[long.duplicated(["bbl", "year"], keep=False), "bbl"]); rec("2 bỏ nhóm BBL trùng trong năm", ids)
    w = long[long.bbl.isin(ids)].set_index(["bbl", "year"]).unstack("year")
    ids = set(w.index[w["ptype"].nunique(axis=1) == 1]); rec("3 cùng loại toà chính", ids)
    g = w["gfa"]; ok = (g.min(axis=1) > 0) & (g.max(axis=1) / g.min(axis=1) - 1 <= gfa_tol); ids &= set(w.index[ok]); rec(f"4 GFA lệch ≤ {gfa_tol:.0%}", ids)
    nc = sum((w[f] > 0).astype(int) for f in NOCOEF).max(axis=1) > 0; ids &= set(w.index[~nc]); rec("5 bỏ nhiên liệu chưa có hệ số", ids)
    E = w["E_p1"]; bad = pd.Series(False, index=w.index)
    for f, cc in COEF["p1"].items():
        sh = (w[f] * cc) / E.replace(0, np.nan); pres = w[f] > 0
        bad |= (pres.any(axis=1) & ~pres.all(axis=1)) & (sh.max(axis=1) > 0.05)
    ids &= set(w.index[~bad]); rec("6 cùng tập nhiên liệu", ids)
    tot = sum(w[f] for f in FUELS)
    okeui = (tot > 0).all(axis=1) & ((w["site_eui"] >= w["eui_p1"]) & (w["site_eui"] <= w["eui_p99"])).all(axis=1)
    ids &= set(w.index[okeui]); rec("7 tiêu thụ > 0, Site EUI trong [p1, p99]", ids)
    L = limits(); yl = years[-1]; last = long[long.year == yl].drop_duplicates("bbl").set_index("bbl")
    ltype = last.ptype.where(last.ptype.isin(L.index), last.use1.where(last.use1.isin(L.index)))
    ids = sorted(i for i in ids if pd.notna(ltype.get(i))); rec("8 có giới hạn ESPM", ids)
    w = w.loc[ids]; D = pd.DataFrame(index=pd.Index(ids, name="bbl"))
    for y in years:
        D[f"gfa_{y}"] = w[("gfa", y)]
        for f in FUELS:
            D[f"{f}_{y}"] = w[(f, y)]
        for p in COEF:
            D[f"E_{p}_{y}"] = w[(f"E_{p}", y)]; D[f"I_{p}_{y}"] = D[f"E_{p}_{y}"] / D[f"gfa_{y}"]
    D["ptype"] = last.loc[ids, "ptype"]; D["L_p1"] = ltype.loc[ids].map(L.L_p1); D["L_p2"] = ltype.loc[ids].map(L.L_p2)
    vc = D.ptype.value_counts(); D["grp"] = D.ptype.where(D.ptype.map(vc) >= 30, "Khác")
    # L_mix theo 1 RCNY §103-14(d)(2)(ii) từ 3 loại lớn nhất của năm cuối khúc (như p1_common.mixed_limits)
    lt = last.loc[ids]
    for p in COEF:
        numr = pd.Series(0.0, index=lt.index); area = pd.Series(0.0, index=lt.index); first = pd.Series(np.nan, index=lt.index)
        for k in ("use1", "use2", "use3"):
            f = lt[k].map(L[f"L_{p}"]); first = first.fillna(f); ar = lt[k + "_gfa"].fillna(0)
            okk = f.notna() & (ar > 0); numr += np.where(okk, f * ar, 0); area += np.where(okk, ar, 0)
        rest = (lt.gfa - area).clip(lower=0).fillna(0)
        D[f"L_mix_{p}"] = ((numr + first * rest) / (area + rest)).fillna(D[f"L_{p}"])
    # quy tắc đuôi trên khúc (P1 TAIL_RULES; T bất kỳ)
    I = D[[f"I_p1_{y}" for y in years]].to_numpy(); G = D[[f"gfa_{y}" for y in years]].to_numpy()
    FP = np.stack([np.column_stack([D[f"{f}_{y}"] > 0 for y in years]) for f in FUELS], axis=2)
    tc = classify_window(I, G, FP, D.index.isin(dupflag), D.grp.to_numpy())
    D["tail_class"] = tc["class"].to_numpy(); D["only_last_undecided"] = tc.only_last_pair_undecided.to_numpy(); D["core"] = ~D.tail_class.isin(["a", "c", "e"])
    D["path"] = D.index.map(c.cbl_path()).fillna("không có")
    man = sum(D[[f"{f}_{y}" for y in years]].sum(axis=1) for f in MANUAL)
    D["auto_egs"] = man.eq(0); D["auto_eg"] = D.auto_egs & D[[f"steam_{y}" for y in years]].sum(axis=1).eq(0)
    D["in_p1"] = D.path.eq("CP0"); D["in_p2"] = D.path.isin(["CP0", "CP1"]); D["gfa_last"] = D[f"gfa_{yl}"]
    D.attrs["years"] = years
    return D, pd.DataFrame(counts), long


# ---------------------------------------------------------------- 3. đại lượng
def pairs(years):
    return list(zip(years[:-1], years[1:]))


def obs(D, per, yrs):
    L = D[f"L_mix_{per}"].to_numpy(); G = D.gfa_last.to_numpy()
    return q.obs_metrics([(D[f"I_{per}_{a}"].to_numpy(), D[f"I_{per}_{b}"].to_numpy(), L, G) for a, b in pairs(yrs)])


def rules_last(D, per, yrs, Lcol=None):
    """Chuyển giữa hai lần xét liền cuối khúc. 1 năm: y_{T-1} → y_T; TB 2 năm: mean(y_{T-2},y_{T-1}) → mean(y_{T-1},y_T); dung sai 5/10 %."""
    L = D[Lcol or f"L_mix_{per}"].to_numpy(); G = D.gfa_last.to_numpy(); I = {y: D[f"I_{per}_{y}"].to_numpy() for y in yrs}; out = {}
    a, b = yrs[-2], yrs[-1]; pen = lambda V, T: PEN * np.maximum(0, V - T) * G; base = pen(I[b], L).sum()
    R = {"1 năm": (I[a], I[b], L), "dung sai 5 %": (I[a], I[b], 1.05 * L), "dung sai 10 %": (I[a], I[b], 1.10 * L)}
    if len(yrs) >= 3:
        z = yrs[-3]; R["TB 2 năm"] = ((I[z] + I[a]) / 2, (I[a] + I[b]) / 2, L)
    for nm, (V0, V1, T) in R.items():
        s0, s1 = V0 > T, V1 > T; P = pen(V1, T)
        out[f"{nm}|D1"] = 100 * (s0 != s1).mean(); out[f"{nm}|D3obs"] = 100 * P[~s0].sum() / P.sum() if P.sum() > 0 else np.nan
        out[f"{nm}|tổng phạt / 1 năm"] = P.sum() / base if base > 0 else np.nan
    if "TB 2 năm" in R:
        out["H4|giảm D3obs tương đối %"] = 100 * (1 - out["TB 2 năm|D3obs"] / out["1 năm|D3obs"]) if out["1 năm|D3obs"] > 0 else np.nan
    return out


def m0_fit(S, per):
    """M0 trên tập đã nhìn: log r đã bỏ xu hướng, gộp mọi cặp, theo nhóm loại; thêm khoá '__all__' để dự báo nhóm lạ."""
    yrs = S.attrs["years"]; g = S.grp.to_numpy(); LR = []; G2 = []
    for a, b in pairs(yrs):
        lr, _ = c.detr(S, per, a, b); LR.append(lr); G2.append(g)
    lr = np.concatenate(LR); gg = np.concatenate(G2); d = {k: np.sort(lr[gg == k]) for k in np.unique(gg)}; d["__all__"] = np.sort(lr)
    return {"d": d}


def m0_keys(P, g):
    return np.array([k if k in P["d"] else "__all__" for k in g])


def h3(D, S, per, yrs, nsim=1000):
    """H3a: bias TB p − tần suất đổi trạng thái thật (bỏ xu hướng), từng cặp; H3b: D3obs (bỏ xu hướng) so mô phỏng M0, gộp cặp."""
    P = m0_fit(S, per); g = m0_keys(P, D.grp.to_numpy()); L = D[f"L_mix_{per}"].to_numpy(); G = D.gfa_last.to_numpy(); A = D[f"in_{per}"].to_numpy()
    out = {}; obs_n = obs_d = 0.0; sim = []; rng = np.random.default_rng(SEED); blocks = []
    for a, b in pairs(yrs):
        Ib = D[f"I_{per}_{a}"].to_numpy(); lr, _ = c.detr(D, per, a, b)
        pex = pm.predict("M0", P, Ib, L, g); s0 = Ib > L; s1 = Ib * np.exp(lr) > L; pf = np.where(s0, 1 - pex, pex); y = (s0 != s1)
        out[f"bias {a}→{b}"] = 100 * (pf.mean() - y.mean()); out[f"bias đang đạt {a}→{b}"] = 100 * (pf[~s0].mean() - y[~s0].mean())
        out[f"bias đang vượt {a}→{b}"] = 100 * (pf[s0].mean() - y[s0].mean()) if s0.any() else np.nan
        Po = PEN * np.maximum(0, Ib * np.exp(lr) - L) * G; obs_n += Po[A & ~s0].sum(); obs_d += Po[A].sum(); blocks.append((Ib, s0))
    for _ in range(nsim):
        nn = dd = 0.0
        for Ib, s0 in blocks:
            Ps = PEN * np.maximum(0, Ib * np.exp(pm.sample("M0", P, Ib, L, g, None, rng)) - L) * G; nn += Ps[A & ~s0].sum(); dd += Ps[A].sum()
        sim.append(100 * nn / dd)
    sim = np.array(sim); out.update({"D3obs (bỏ xu hướng)": 100 * obs_n / obs_d, "D3 mô phỏng p05": np.quantile(sim, 0.05), "D3 mô phỏng trung vị": np.median(sim),
                                     "D3 mô phỏng p95": np.quantile(sim, 0.95)})
    return out, pf, y


def tstar_seen(S):
    """t*_obs (đường tần suất, CP0 lõi multifamily, kỳ 2024–29) và t*_M0 (β = 1,0, 1 năm, α 10 %) ước trên tập đã nhìn."""
    A = S[S.in_p1 & S.core & S.ptype.eq("Multifamily Housing")]; yrs = S.attrs["years"]; L = A.L_mix_p1.to_numpy()
    x = np.concatenate([A[f"I_p1_{a}"].to_numpy() / L for a, _ in pairs(yrs)]); yv = np.concatenate([A[f"I_p1_{b}"].to_numpy() > L for _, b in pairs(yrs)]).astype(float)
    T, t_obs = q.freq_curve(x, yv)
    C = S[S.core]; m = C.grp.eq("Multifamily Housing").to_numpy(); r = np.concatenate([c.detr(C, "p1", a, b)[0][m] for a, b in pairs(yrs)])
    t_m0 = float(np.exp(-np.quantile((r[:, None] + 1.0 * pr.D1H[None, :]).ravel(), 0.90)))
    return t_obs, t_m0, T


def h5(D, t, yrs):
    A = D[D.in_p1 & D.core & D.ptype.eq("Multifamily Housing")]; L = A.L_mix_p1.to_numpy()
    x = np.concatenate([A[f"I_p1_{a}"].to_numpy() / L for a, _ in pairs(yrs)]); yv = np.concatenate([A[f"I_p1_{b}"].to_numpy() > L for _, b in pairs(yrs)])
    band = 0.03; m = (x >= t - band) & (x <= t)
    if m.sum() < 100:
        band = 0.05; m = (x >= t - band) & (x <= t)
    return 100 * yv[m].mean() if m.any() else np.nan, int(m.sum()), band


def verdict_h5(v):
    return "CHƯA TÍNH" if np.isnan(v) else ("ĐẠT" if v <= 10 else ("ĐẠT MỘT PHẦN" if v <= 15 else "TRƯỢT"))


# ---------------------------------------------------------------- 4. chạy
def boot(fn, D, nboot):
    return c.boot_rows(fn, D, nboot, SEED)


def hyp_block(D, yrs, nboot, tag=""):
    """H1, H2 (hai kỳ), H4, H6 + P(vượt|đạt) cho một biến thể (lớp lõi trừ khi biến thể nói khác). Trả list dòng."""
    rows = []
    for per in ("p1", "p2"):
        A = D[D[f"in_{per}"]]
        r = boot(lambda d: obs(d, per, yrs), A, nboot)
        for k in ("D1", "P_vuot_khi_dat", "H6_P_dat_khi_vuot", "D3obs"):
            rows.append({"biến thể": tag, "kỳ": PERNAME[per], "đại lượng": k, "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": len(A), "n_obs": r["n_obs"]})
        if per == "p1" and len(yrs) >= 3:
            r = boot(lambda d: rules_last(d, per, yrs), A, nboot)
            for k in [k for k in r if not k.endswith(("_lo", "_hi"))]:
                rows.append({"biến thể": tag, "kỳ": PERNAME[per], "đại lượng": f"luật {yrs[-2]}→{yrs[-1]}: {k}", "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": len(A)})
    return rows


def get(rows, tag, per, key):
    for r in rows:
        if r["biến thể"] == tag and r["kỳ"] == PERNAME[per] and r["đại lượng"] == key:
            return r
    return {"value": np.nan, "lo": np.nan, "hi": np.nan, "n_bldg": 0}


def main(set_, nboot):
    cfg = SETS[set_]; yrs = cfg["years"]; out = HERE / cfg["out"]; out.mkdir(exist_ok=True); lab = LABEL[set_]
    t0 = time.strftime("%Y-%m-%d %H:%M:%S"); me = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    S, Scnt, _ = build_panel("seen", SETS["seen"]["years"], outdir=out if set_ == "seen" else None)
    D, cnt, long = (S, Scnt, None) if set_ == "seen" else build_panel(set_, yrs, outdir=out)
    if set_ == "seen":
        long = build_panel("seen", yrs)[2]
    cnt.to_csv(out / "filter_counts.csv", index=False, encoding="utf-8")
    D["size"] = np.where(D.gfa_last > 50000, "> 50k", np.where(D.gfa_last >= 25000, "25–50k", "< 25k"))
    Dm = D[D["size"].eq("> 50k")]                                         # kết quả chính trên > 50.000 ft²
    rows = hyp_block(Dm[Dm.core], yrs, nboot, "chính (lõi, > 50k)")
    # ---- H3, H5
    t_obs, t_m0, Tseen = tstar_seen(S); h3rows = {}
    for per in ("p1", "p2"):
        h3rows[per], pf, yv = h3(Dm, S, per, yrs)
        if per == "p1":
            bi = np.digitize(pf, pm.PB[1:-1])
            pd.DataFrame([{"p_bin": f"[{pm.PB[j]:.2f}, {min(pm.PB[j+1],1):.2f})", "n": int((bi == j).sum()), "pred_mean": pf[bi == j].mean(), "obs_rate": yv[bi == j].mean()}
                          for j in range(len(pm.PB) - 1) if (bi == j).any()]).to_csv(out / "m0_reliability_last_pair.csv", index=False, encoding="utf-8")
    h5o = h5(Dm, t_obs, yrs); h5m = h5(Dm, t_m0, yrs)
    # ---- bảng giả thuyết
    H1 = get(rows, "chính (lõi, > 50k)", "p1", "D1"); H2a = get(rows, "chính (lõi, > 50k)", "p1", "D3obs"); H2b = get(rows, "chính (lõi, > 50k)", "p2", "D3obs")
    H6 = get(rows, "chính (lõi, > 50k)", "p1", "H6_P_dat_khi_vuot"); PV = get(rows, "chính (lõi, > 50k)", "p1", "P_vuot_khi_dat")
    H4r = get(rows, "chính (lõi, > 50k)", "p1", f"luật {yrs[-2]}→{yrs[-1]}: H4|giảm D3obs tương đối %"); H4t = get(rows, "chính (lõi, > 50k)", "p1", f"luật {yrs[-2]}→{yrs[-1]}: TB 2 năm|tổng phạt / 1 năm")
    b3a = [v for k, v in {**{f"p1 {k}": v for k, v in h3rows["p1"].items()}, **{f"p2 {k}": v for k, v in h3rows["p2"].items()}}.items() if k.split(" ", 1)[1].startswith("bias ") and "đang" not in k]
    hy = [
        {"H": "H1", "đại lượng": "D1 thô, lõi, CP0, 2024–29 (%/cặp)", "estimate": H1["value"], "lo": H1["lo"], "hi": H1["hi"], "n": H1["n_bldg"], "ngưỡng": "≥ 3 và cận dưới > 1,5",
         "kết quả": "ĐẠT" if H1["value"] >= 3 and H1["lo"] > 1.5 else "TRƯỢT"},
        {"H": "H2", "đại lượng": "D3obs lõi: 2024–29 | 2030–34 (%)", "estimate": f"{H2a['value']:.2f} | {H2b['value']:.2f}", "lo": f"{H2a['lo']:.2f} | {H2b['lo']:.2f}",
         "hi": f"{H2a['hi']:.2f} | {H2b['hi']:.2f}", "n": f"{H2a['n_bldg']} | {H2b['n_bldg']}", "ngưỡng": "≥ 3 ở ít nhất một kỳ",
         "kết quả": "ĐẠT" if max(H2a["value"], H2b["value"]) >= 3 else "TRƯỢT"},
        {"H": "H3a", "đại lượng": "bias M0 (điểm %), mọi cặp, hai kỳ", "estimate": "; ".join(f"{v:+.2f}" for v in b3a), "lo": "", "hi": "", "n": len(Dm), "ngưỡng": "|bias| ≤ 2 ở mọi cặp",
         "kết quả": "ĐẠT" if all(abs(v) <= 2 for v in b3a) else "TRƯỢT"},
        {"H": "H3b", "đại lượng": "D3obs (bỏ xu hướng) trong [p05, p95] mô phỏng M0, 2024–29", "estimate": h3rows["p1"]["D3obs (bỏ xu hướng)"], "lo": h3rows["p1"]["D3 mô phỏng p05"],
         "hi": h3rows["p1"]["D3 mô phỏng p95"], "n": int(Dm.in_p1.sum()), "ngưỡng": "trong khoảng (kỳ vọng ghi trước: không đạt)",
         "kết quả": "ĐẠT" if h3rows["p1"]["D3 mô phỏng p05"] <= h3rows["p1"]["D3obs (bỏ xu hướng)"] <= h3rows["p1"]["D3 mô phỏng p95"] else "TRƯỢT"},
        {"H": "H4", "đại lượng": "TB 2 năm: giảm D3obs tương đối % | tổng phạt / 1 năm", "estimate": f"{H4r['value']:.1f} | {H4t['value']:.3f}", "lo": f"{H4r['lo']:.1f} | {H4t['lo']:.3f}",
         "hi": f"{H4r['hi']:.1f} | {H4t['hi']:.3f}", "n": H4r["n_bldg"], "ngưỡng": "≥ 30 % và tổng trong [0,90; 1,10]",
         "kết quả": "CHƯA TÍNH (T < 3)" if np.isnan(H4r["value"]) else ("ĐẠT" if H4r["value"] >= 30 and abs(H4t["value"] - 1) <= 0.10 else "TRƯỢT")},
        {"H": "H5", "đại lượng": f"P(vượt năm sau) trong băng, multifamily lõi CP0; t*_obs = {t_obs:.3f} (kết luận) | t*_M0 = {t_m0:.3f}",
         "estimate": f"{h5o[0]:.2f} | {h5m[0]:.2f}", "lo": "", "hi": "", "n": f"{h5o[1]} | {h5m[1]} (băng ±{h5o[2]} | ±{h5m[2]})", "ngưỡng": "≤ 10 đạt; 10–15 một phần; > 15 trượt",
         "kết quả": f"{verdict_h5(h5o[0])} (M0: {verdict_h5(h5m[0])})"},
        {"H": "H6", "đại lượng": "P(đạt năm sau | đang vượt), thô, lõi, CP0, 2024–29 (%)", "estimate": H6["value"], "lo": H6["lo"], "hi": H6["hi"], "n": H6["n_bldg"],
         "ngưỡng": "≥ 15 và cận dưới > 10", "kết quả": "ĐẠT" if H6["value"] >= 15 and H6["lo"] > 10 else "TRƯỢT"},
        {"H": "(kèm H6)", "đại lượng": "P(vượt năm sau | đang đạt), thô, lõi, CP0, 2024–29 (%)", "estimate": PV["value"], "lo": PV["lo"], "hi": PV["hi"], "n": PV["n_bldg"], "ngưỡng": "báo kèm", "kết quả": "—"},
    ]
    if set_ == "seen":
        for h in hy:
            h["kết quả"] = "(chạy thử) " + str(h["kết quả"])
    # ---- độ nhạy prereg §6 (H1, H2, H4, H6)
    sens = []
    var = {"lớp toàn phân phối": Dm, "chỉ điện + gas": Dm[Dm.core & Dm.auto_eg], "điện + gas + steam": Dm[Dm.core & Dm.auto_egs],
           "bỏ văn phòng": Dm[Dm.core & ~Dm.ptype.eq("Office")]}
    if (D["size"] == "25–50k").sum() >= 30:
        var["nhóm 25–50k (lõi)"] = D[D.core & D["size"].eq("25–50k")]
    for nm, V in var.items():
        sens += hyp_block(V, yrs, nboot, nm)
    Vs = Dm[Dm.core].copy()
    for p in ("p1", "p2"):
        Vs[f"L_mix_{p}"] = Vs[f"L_{p}"]
    sens += hyp_block(Vs, yrs, nboot, "giới hạn một loại chính")
    for tol in (0.02, 0.10):
        Dt = build_panel(set_, yrs, gfa_tol=tol)[0]; Dt = Dt[(Dt.gfa_last > 50000) & Dt.core]; sens += hyp_block(Dt, yrs, nboot, f"GFA lệch ≤ {tol:.0%}")
    # D4 dải bền ±1,96σ (năm cuối, CP0 lõi, 2024–29)
    C = Dm[Dm.core]; x = np.concatenate([c.detr(C, "p1", a, b)[0] for a, b in pairs(yrs)]); gg = np.concatenate([C.grp.to_numpy()] * len(pairs(yrs)))
    s = {k: 1.4826 * np.median(np.abs(x[gg == k] - np.median(x[gg == k]))) for k in np.unique(gg)}; sg = np.array([s[k] for k in C.grp])
    I0 = C[f"I_p1_{yrs[-1]}"].to_numpy(); L0 = C.L_mix_p1.to_numpy(); z = (I0 >= L0 * np.exp(-1.96 * sg)) & (I0 <= L0 * np.exp(1.96 * sg)); A = C.in_p1.to_numpy()
    Pn = PEN * np.maximum(0, I0 - L0) * C.gfa_last.to_numpy()
    sens.append({"biến thể": "D4 dải bền ±1,96σ", "kỳ": "2024–29", "đại lượng": "% toà CP0 trong dải", "value": 100 * z[A].mean(), "n_bldg": int(A.sum())})
    sens.append({"biến thể": "D4 dải bền ±1,96σ", "kỳ": "2024–29", "đại lượng": "% tiền phạt CP0 trong dải", "value": 100 * Pn[A & z].sum() / Pn[A].sum() if Pn[A].sum() > 0 else np.nan, "n_bldg": int(A.sum())})
    # ---- phân tích phụ prereg §5b, §7
    sec = []
    C1 = Dm[Dm.core & Dm.in_p1]; qq = np.digitize(C1.gfa_last, GFA_CUTS)
    for j in range(4):
        Cj = C1[qq == j]; r = boot(lambda d: obs(d, "p1", yrs), Cj, nboot)
        for k in ("D1", "P_vuot_khi_dat", "H6_P_dat_khi_vuot", "D3obs"):
            sec.append({"mục": "§5b tứ phân vị GFA (lõi, CP0, 2024–29)", "nhóm": f"Q{j+1}", "đại lượng": k, "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": len(Cj)})
    for nm, mask in (("CP0", D.path.eq("CP0")), ("CP0+CP1", D.path.isin(["CP0", "CP1"])), ("Art. 321", D.path.eq("A321")), ("CP2", D.path.eq("CP2"))):
        Dx = D[mask & D.core & (D.gfa_last > 50000)]
        if len(Dx) >= 30:
            r = boot(lambda d: obs(d, "p1", yrs), Dx, nboot)
            for k in ("D1", "P_vuot_khi_dat", "H6_P_dat_khi_vuot", "D3obs"):
                sec.append({"mục": "§2 tách lộ trình (lõi, > 50k, giới hạn 2024–29)", "nhóm": nm, "đại lượng": k, "value": r[k], "lo": r[k + "_lo"], "hi": r[k + "_hi"], "n_bldg": len(Dx)})
    # so số thật CY2024 (DOB: 470/10.437 = 4,5 % vượt; 149/470 = 32 % vượt < 10 %)
    yl = yrs[-1]
    for nm, X in (("panel ổn định, CP0, toàn phân phối", D[D.in_p1]), ("panel ổn định, CP0, > 50k", Dm[Dm.in_p1])):
        rr = X[f"I_p1_{yl}"] / X.L_mix_p1; ex = rr > 1
        sec.append({"mục": f"§7 so số thật DOB (năm {yl})", "nhóm": nm, "đại lượng": "% vượt", "value": 100 * ex.mean(), "n_bldg": len(X)})
        sec.append({"mục": f"§7 so số thật DOB (năm {yl})", "nhóm": nm, "đại lượng": "% số toà vượt mà vượt < 10 %", "value": 100 * (rr[ex] <= 1.10).mean() if ex.any() else np.nan, "n_bldg": int(ex.sum())})
    lr_ = long[long.year == yl].drop_duplicates("bbl", keep=False).set_index("bbl"); cp = c.cbl_path(); Lt = limits()
    lr_ = lr_[lr_.index.map(cp).fillna("") == "CP0"]; lt_ = lr_.ptype.where(lr_.ptype.isin(Lt.index), lr_.use1.where(lr_.use1.isin(Lt.index)))
    Iy = lr_.E_p1 / lr_.gfa; Ly = lt_.map(Lt.L_p1); okk = Iy.notna() & Ly.notna() & (lr_.gfa > 0) & (lr_.E_p1 > 0); rr = (Iy / Ly)[okk]
    sec.append({"mục": f"§7 so số thật DOB (năm {yl})", "nhóm": "mọi dòng CP0 của file năm cuối (trước lọc ổn định, giới hạn một loại)", "đại lượng": "% vượt", "value": 100 * (rr > 1).mean(), "n_bldg": len(rr)})
    sec.append({"mục": f"§7 so số thật DOB (năm {yl})", "nhóm": "mọi dòng CP0 của file năm cuối (trước lọc ổn định, giới hạn một loại)", "đại lượng": "% số toà vượt mà vượt < 10 %",
                "value": 100 * (rr[rr > 1] <= 1.10).mean(), "n_bldg": int((rr > 1).sum())})
    # cú sốc chung: β ước lại trên các cặp (tập đã nhìn + tập này), qua gốc; chỉ báo (H5 dùng β = 1,0)
    W = pd.read_csv(ROOT / "_data" / "N09" / "weather" / "GSOM_USW00094728.csv", usecols=["DATE", "HTDD"]); W["yr"] = W.DATE.str[:4].astype(int)
    Hh = W.groupby("yr").HTDD.agg(["sum", "count"]); Hh = Hh[Hh["count"] == 12]["sum"]
    for gname in ("Multifamily Housing", "Office", "TẤT CẢ"):
        xs, ys = [], []
        for X in ([S] if set_ == "seen" else [S, D]):
            m = np.ones(len(X), bool) if gname == "TẤT CẢ" else X.grp.eq(gname).to_numpy(); yy = X.attrs["years"]
            for a, b in pairs(yy):
                if a in Hh.index and b in Hh.index:
                    xs.append(np.log(Hh[b] / Hh[a])); ys.append(np.median(np.log(X[f"I_p1_{b}"].to_numpy() / X[f"I_p1_{a}"].to_numpy())[m]))
        xs, ys = np.array(xs), np.array(ys); beta = (xs * ys).sum() / (xs ** 2).sum() if len(xs) else np.nan
        sec.append({"mục": "§7 cú sốc chung (chỉ báo)", "nhóm": gname, "đại lượng": f"β ước lại qua gốc, {len(xs)} cặp", "value": beta, "n_bldg": np.nan})
    # luật TB 3 năm (chỉ khi T = 3; mô tả)
    if len(yrs) == 3:
        X = Dm[Dm.core & Dm.in_p1]; L = X.L_mix_p1.to_numpy(); G = X.gfa_last.to_numpy(); I3 = sum(X[f"I_p1_{y}"].to_numpy() for y in yrs) / 3; Iy = X[f"I_p1_{yl}"].to_numpy()
        sec.append({"mục": "§7 luật TB 3 năm (mô tả, một lần xét)", "nhóm": "lõi CP0", "đại lượng": "% vượt TB 3 năm | % vượt năm cuối", "value": f"{100*(I3>L).mean():.2f} | {100*(Iy>L).mean():.2f}", "n_bldg": len(X)})
        sec.append({"mục": "§7 luật TB 3 năm (mô tả, một lần xét)", "nhóm": "lõi CP0", "đại lượng": "tổng phạt TB 3 năm / năm cuối", "value": (np.maximum(0, I3 - L) * G).sum() / (np.maximum(0, Iy - L) * G).sum(), "n_bldg": len(X)})
    tcount = D.tail_class.value_counts()
    ex = D[D.tail_class != ""]
    for k in "abcdef":
        sec.append({"mục": f"§7 quy tắc đuôi T = {len(yrs)}", "nhóm": k, "đại lượng": "% ca cực trị", "value": 100 * (ex.tail_class == k).mean() if len(ex) else np.nan, "n_bldg": int(tcount.get(k, 0))})
    sec.append({"mục": f"§7 quy tắc đuôi T = {len(yrs)}", "nhóm": "f chỉ vì cặp cuối", "đại lượng": "% ca cực trị", "value": 100 * (ex.tail_class.eq("f") & ex.only_last_undecided).mean() if len(ex) else np.nan, "n_bldg": len(ex)})
    # ---- ghi file
    head = f"# {lab} | run_h1_h6.py sha256 {me} | prereg 962b5b7a…cb052 | {t0}\n"
    h3df = pd.DataFrame([{"kỳ": PERNAME[p], "đại lượng": k, "value": v} for p in ("p1", "p2") for k, v in h3rows[p].items()])
    for df, fn in ((pd.DataFrame(hy), "hypotheses.csv"), (h3df, "h3_details.csv"), (pd.DataFrame(rows), "main_quantities.csv"), (pd.DataFrame(sens), "sensitivity.csv"), (pd.DataFrame(sec), "secondary.csv")):
        with open(out / fn, "w", encoding="utf-8", newline="") as fh:
            fh.write(head); df.to_csv(fh, index=False)
    json.dump({"set": set_, "label": lab, "years": yrs, "n_panel": len(D), "n_main_gt50k": len(Dm), "n_core_cp0": int((Dm.core & Dm.in_p1).sum()), "t_obs_seen": t_obs,
               "t_m0_seen_beta1": t_m0, "script_sha256": me, "started": t0, "finished": time.strftime("%Y-%m-%d %H:%M:%S")}, open(out / "run_meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    figs(out, lab, Tseen, D, Dm, yrs, sec, rows)
    pd.set_option("display.width", 250); print(pd.DataFrame(hy).to_string())
    return hy


def figs(out, lab, Tseen, D, Dm, yrs, sec, rows):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    A = Dm[Dm.in_p1 & Dm.core & Dm.ptype.eq("Multifamily Housing")]; L = A.L_mix_p1.to_numpy()
    x = np.concatenate([A[f"I_p1_{a}"].to_numpy() / L for a, _ in pairs(yrs)]); yv = np.concatenate([A[f"I_p1_{b}"].to_numpy() > L for _, b in pairs(yrs)]).astype(float)
    T, _ = q.freq_curve(x, yv); T.to_csv(out / "freq_curve.csv", index=False, encoding="utf-8")
    fig, ax = plt.subplots(figsize=(5, 3.6)); ax.plot(Tseen.center, Tseen.pav, "k-", label="thăm dò 2015–17 (PAV)"); ax.plot(T.center, T.pav, "C1-", label=f"tập này {yrs[0]}–{yrs[-1]} (PAV)")
    ax.scatter(T.center, T.rate, s=8, c="C1"); ax.axhline(0.10, ls="--", c="grey", lw=0.8); ax.set_xlabel("I_t / L"); ax.set_ylabel("P(vượt năm sau)")
    ax.set_title(f"{lab}\nmultifamily lõi CP0, kỳ 2024–29", fontsize=7); ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(out / "fig_freq_curve.png", dpi=150); plt.close(fig)
    R = pd.DataFrame([r for r in rows if r["kỳ"] == "2024–29" and "D3obs" in r["đại lượng"] and "luật" in r["đại lượng"]])
    if len(R):
        R.to_csv(out / "d3obs_by_rule.csv", index=False, encoding="utf-8")
        fig, ax = plt.subplots(figsize=(5, 3.2)); lbl = [s.split(": ")[1].split("|")[0] for s in R["đại lượng"]]
        ax.bar(lbl, R.value, yerr=[R.value - R.lo, R.hi - R.value], color="C0"); ax.set_ylabel("D3obs (%)"); ax.set_title(f"{lab}\nD3obs theo luật, lõi CP0", fontsize=7)
        fig.tight_layout(); fig.savefig(out / "fig_d3obs_by_rule.png", dpi=150); plt.close(fig)
    S = pd.DataFrame([s for s in sec if s["mục"].startswith("§5b")])
    if len(S):
        S.to_csv(out / "transitions_by_gfa_quartile.csv", index=False, encoding="utf-8")
        fig, ax = plt.subplots(figsize=(5, 3.2))
        for k, cc in (("H6_P_dat_khi_vuot", "C2"), ("P_vuot_khi_dat", "C3")):
            s = S[S["đại lượng"] == k]; ax.errorbar(s.nhóm, s.value, yerr=[s.value - s.lo, s.hi - s.value], fmt="o-", c=cc, label=k)
        ax.set_ylabel("%"); ax.legend(fontsize=7); ax.set_title(f"{lab}\nxác suất chuyển theo tứ phân vị GFA", fontsize=7); fig.tight_layout(); fig.savefig(out / "fig_transitions_gfa.png", dpi=150); plt.close(fig)
    M = pd.read_csv(out / "m0_reliability_last_pair.csv")
    fig, ax = plt.subplots(figsize=(4, 4)); ax.plot(M.pred_mean, M.obs_rate, "o-"); ax.plot([0, 1], [0, 1], "k--", lw=0.8)
    ax.set_xlabel("p dự báo M0"); ax.set_ylabel("tần suất thật"); ax.set_title(f"{lab}\nreliability M0, cặp cuối, 2024–29", fontsize=7); fig.tight_layout(); fig.savefig(out / "fig_m0_reliability.png", dpi=150); plt.close(fig)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--set", choices=list(SETS), required=True); a.add_argument("--nboot", type=int, default=NBOOT)
    a.add_argument("--raw", default=None, help="chỉ cho --set csvtest: thư mục chứa LL84_CY2015–17.csv tự xuất"); o = a.parse_args()
    if o.raw:
        assert o.set == "csvtest", "--raw chỉ dùng cho csvtest"; RAW_DIR = Path(o.raw)
    main(o.set, o.nboot)
