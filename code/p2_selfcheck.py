"""N09 P2 tự kiểm: prereg băm còn khớp; chạy lại p2_seen_ref và p2_dof (--check) ra đúng số trong file; không có Socrata/khoá/email trong log."""
import hashlib, re, io, contextlib
import numpy as np, pandas as pd
import p2_common as q, p2_seen_ref, p2_dof
h = open(q.P2 / "PREREG_P2_N09.sha256").read().split()[0]
print("prereg băm khớp:", hashlib.sha256(open(q.P2 / "PREREG_P2_N09.md", "rb").read()).hexdigest() == h)
def same(df, fn):
    f = pd.read_csv(q.P2 / fn, comment="#"); a = df.reset_index(drop=True)
    num = f.select_dtypes("number").columns
    return f.shape == a.shape and np.allclose(f[num].to_numpy(float), a[num].to_numpy(float), equal_nan=True, rtol=1e-9)
with contextlib.redirect_stdout(io.StringIO()):
    R = p2_seen_ref.main(q.c.NBOOT, True); O = p2_dof.main(q.c.NBOOT, True)
print("seen_reference khớp:", same(R, "seen_reference.csv"))
for fn, df in O.items(): print(fn, "khớp:", same(df, fn))
bad = re.compile(r"(?i)socrata|/resource/|/api/views|data\.cityofnewyork|@gmail|api[_-]?key|token=")
hits = [p.name for p in q.P2.glob("*") if p.is_file() and p.suffix in (".csv", ".txt", ".log") and bad.search(p.read_text(encoding="utf-8", errors="ignore"))]
print("log có chuỗi cấm:", hits or "không")
