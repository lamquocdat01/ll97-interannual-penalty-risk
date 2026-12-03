"""N09 P1 Việc 5 — cú sốc chung theo năm (THĂM DÒ, tập đã nhìn). Ra P1/common_shock.csv.
Thời tiết: NOAA NCEI Global Summary of the Month, trạm USW00094728 (Central Park), HDD/CDD (°F, nền 65 °F) cộng theo năm lịch
(GSOY tính HDD theo mùa sưởi nên không dùng). Nguồn và hash: P1/fetch_log.csv."""
import numpy as np, pandas as pd
import p1_common as c

W = pd.read_csv(c.ROOT / "_data" / "N09" / "weather" / "GSOM_USW00094728.csv", usecols=["DATE", "HTDD", "CLDD"])
W["yr"] = W.DATE.str[:4].astype(int); cnt = W.groupby("yr").HTDD.count()
Y = W.groupby("yr")[["HTDD", "CLDD"]].sum(min_count=12); Y = Y[cnt.reindex(Y.index) == 12].dropna()
NORM = list(range(1996, 2026)); H = Y.loc[NORM]
rows = []
def add(sec, item, val, note=""): rows.append({"section": sec, "item": item, "value": val, "note": note})
for y in c.Y:
    add("thời tiết", f"HDD {y} (năm lịch)", Y.HTDD[y]); add("thời tiết", f"CDD {y} (năm lịch)", Y.CLDD[y])
add("thời tiết", "HDD TB 1996–2025", H.HTDD.mean()); add("thời tiết", "sd log HDD 1996–2025", np.log(H.HTDD).std(ddof=1))
dH = np.diff(np.log(H.HTDD.to_numpy())); add("thời tiết", "sd Δlog HDD năm kề 1996–2025 (29 hiệu)", dH.std(ddof=1))
dC = np.diff(np.log(H.CLDD.to_numpy())); add("thời tiết", "sd Δlog CDD năm kề 1996–2025", dC.std(ddof=1))
x = {"a": np.log(Y.HTDD[2016] / Y.HTDD[2015]), "b": np.log(Y.HTDD[2017] / Y.HTDD[2016])}
xc = {"a": np.log(Y.CLDD[2016] / Y.CLDD[2015]), "b": np.log(Y.CLDD[2017] / Y.CLDD[2016])}
for k in "ab": add("thời tiết", f"Δlog HDD cặp {k}", x[k]); add("thời tiết", f"Δlog CDD cặp {k}", xc[k])

D = c.build()
long = pd.read_parquet(c.ROOT / "_data" / "N09" / "panel_2014_2017.parquet")
eui = long[long.bbl.isin(D.index)].pivot_table(index="bbl", columns="year", values=["site_eui", "wn_site_eui"], aggfunc="first")
beta = {}
for per in c.PER:
    for t in ("Multifamily Housing", "Office", "TẤT CẢ"):
        m = np.ones(len(D), bool) if t == "TẤT CẢ" else D.grp.eq(t).to_numpy(); ys = {}
        for k, (a, b) in (("a", (2015, 2016)), ("b", (2016, 2017))):
            lr = np.log(D[f"I_{per}_{b}"].to_numpy() / D[f"I_{per}_{a}"].to_numpy())[m]
            ys[k] = np.median(lr); add(f"trung vị bị chia ở S0 ({c.PERNAME[per]})", f"{t}, cặp {a}→{b}: thay đổi phát thải chung %", 100 * (np.exp(ys[k]) - 1), f"n={m.sum()}")
        b_ = (x["a"] * ys["a"] + x["b"] * ys["b"]) / (x["a"] ** 2 + x["b"] ** 2); beta[(per, t)] = b_
        add(f"độ nhạy HDD ({c.PERNAME[per]})", f"{t}: hệ số co giãn phát thải theo HDD (qua gốc, 2 cặp)", b_, "2 điểm, độ tin cậy rất thấp")
        A2 = np.array([[x["a"], xc["a"]], [x["b"], xc["b"]]]); sol = np.linalg.solve(A2, [ys["a"], ys["b"]])
        add(f"độ nhạy HDD ({c.PERNAME[per]})", f"{t}: giải đúng HDD + CDD (2 phương trình, 2 ẩn)", f"HDD {sol[0]:.3f}; CDD {sol[1]:.3f}", "không có bậc tự do; chỉ để thấy độ bất định")
# Đối chiếu: ESPM chuẩn hoá thời tiết (Site EUI / Weather Normalized Site EUI) theo năm
for t in ("Multifamily Housing", "Office", "TẤT CẢ"):
    idx = D.index if t == "TẤT CẢ" else D.index[D.grp.eq(t)]
    w = {y: np.log(eui.loc[idx, ("site_eui", y)] / eui.loc[idx, ("wn_site_eui", y)]).replace([np.inf, -np.inf], np.nan).dropna() for y in c.Y}
    for y in c.Y: add("ESPM chuẩn hoá thời tiết", f"{t}: trung vị log(Site EUI / WN Site EUI) {y}", w[y].median(), f"n={len(w[y])}")
    dw = {"a": w[2016].median() - w[2015].median(), "b": w[2017].median() - w[2016].median()}
    eb = (x["a"] * dw["a"] + x["b"] * dw["b"]) / (x["a"] ** 2 + x["b"] ** 2)
    add("ESPM chuẩn hoá thời tiết", f"{t}: co giãn Site EUI theo HDD ngầm định trong ESPM (qua gốc, 2 cặp)", eb, "EUI năng lượng site, không phải phát thải")
# Thành phần chung để cộng vào biên an toàn: c = exp(β·Δlog HDD), Δlog HDD ~ 29 hiệu năm kề 1996–2025
for (per, t), b_ in beta.items():
    cs = np.exp(b_ * dH)
    add(f"cú sốc chung đề xuất ({c.PERNAME[per]})", f"{t}: sd log c = |β|·sd ΔlogHDD", abs(b_) * dH.std(ddof=1))
    for nm, z in (("+1σ", 1), ("+2σ", 2)):
        add(f"cú sốc chung đề xuất ({c.PERNAME[per]})", f"{t}: kịch bản {nm} (% phát thải)", 100 * (np.exp(abs(b_) * z * dH.std(ddof=1)) - 1))
    add(f"cú sốc chung đề xuất ({c.PERNAME[per]})", f"{t}: p90 của c từ 29 hiệu thực (% phát thải)", 100 * (np.quantile(cs, 0.9) - 1))
R = pd.DataFrame(rows)
with open(c.P1 / "common_shock.csv", "w", encoding="utf-8", newline="") as fh:
    fh.write(f"# {c.HEAD}\n"); R.to_csv(fh, index=False)
pd.set_option("display.width", 220); print(R.to_string(max_colwidth=80))
