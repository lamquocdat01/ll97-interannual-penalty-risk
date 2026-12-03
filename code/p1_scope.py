"""N09 P1 Việc 2 — phạm vi: lộ trình CBL × lớp × loại toà; toà hỗn hợp (giới hạn theo diện tích từng loại); cờ nhiên liệu tự tải.
Ra P1/scope_counts.csv. THĂM DÒ trên tập đã nhìn."""
import numpy as np, pandas as pd
import p1_common as c
D = c.build(); rows = []
def add(sec, key, val, n_mf=None, n_off=None): rows.append({"section": sec, "item": key, "n": val, "n_multifamily": n_mf, "n_office": n_off})
mf, of = D.ptype.eq("Multifamily Housing"), D.ptype.eq("Office")
for k in ["CP0", "CP1", "CP2", "A321", "không có"]:
    m = D.path.eq(k); add("lộ trình CBL CY2025", k, int(m.sum()), int((m & mf).sum()), int((m & of).sum()))
for nm, m in (("tập tiền phạt 2024–29 (CP0)", D.in_p1), ("tập tiền phạt 2030–34 (CP0+CP1)", D.in_p2), ("tập riêng E1/E2 (A321+CP2+không có)", ~D.in_p2)):
    for ln, f in c.LAYERS.items():
        mm = m.to_numpy() & f(D); add(nm, ln, int(mm.sum()), int((mm & mf.to_numpy()).sum()), int((mm & of.to_numpy()).sum()))
add("toà hỗn hợp", "có ≥ 2 loại trong 3 loại lớn nhất (GFA > 0)", int((D.n_uses_top3 > 1).sum()), int(((D.n_uses_top3 > 1) & mf).sum()), int(((D.n_uses_top3 > 1) & of).sum()))
add("toà hỗn hợp", "danh sách loại sử dụng > 3 (phần dư gán hệ số loại lớn nhất)", int((D.n_uses_list > 3).sum()))
for p in c.PER:
    rel = D[f"L_mix_{p}"] / D[f"L_{p}"] - 1; m = rel.abs() > 0.02
    add(f"toà hỗn hợp {c.PERNAME[p]}", "giới hạn đổi > 2 % so với 'một loại chính'", int(m.sum()), int((m & mf).sum()), int((m & of).sum()))
    add(f"toà hỗn hợp {c.PERNAME[p]}", "giới hạn đổi > 10 %", int((rel.abs() > 0.10).sum()))
    s_old = D[f"I_{p}_2017"] > D[f"L_{p}"]; s_new = D[f"I_{p}_2017"] > D[f"L_mix_{p}"]
    add(f"toà hỗn hợp {c.PERNAME[p]}", "đổi trạng thái 2017 khi dùng L_mix", int((s_old != s_new).sum()))
    add(f"toà hỗn hợp {c.PERNAME[p]}", "số toà vượt 2017 (L một loại / L_mix)", f"{int(s_old.sum())} / {int(s_new.sum())}")
    pen_old = (c.PEN * np.maximum(0, D[f"I_{p}_2017"] - D[f"L_{p}"]) * D.gfa_2017).sum(); pen_new = (c.PEN * np.maximum(0, D[f"I_{p}_2017"] - D[f"L_mix_{p}"]) * D.gfa_2017).sum()
    add(f"toà hỗn hợp {c.PERNAME[p]}", "tổng tiền phạt 2017 L_mix / L một loại", round(pen_new / pen_old, 4))
add("nhiên liệu", "chỉ điện + gas cả 3 năm (auto_eg)", int(D.auto_eg.sum()), int((D.auto_eg & mf).sum()), int((D.auto_eg & of).sum()))
add("nhiên liệu", "điện + gas + steam, không dầu/diesel/propane (auto_egs)", int(D.auto_egs.sum()), int((D.auto_egs & mf).sum()), int((D.auto_egs & of).sum()))
add("nhiên liệu", "có dầu/diesel/propane ít nhất 1 năm", int((~D.auto_egs).sum()), int((~D.auto_egs & mf).sum()), int((~D.auto_egs & of).sum()))
add("kiểm", "tổng panel", len(D), int(mf.sum()), int(of.sum()))
R = pd.DataFrame(rows); R.to_csv(c.P1 / "scope_counts.csv", index=False); print(R.to_string())
