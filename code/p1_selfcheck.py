"""N09 P1 — tự kiểm: chạy lại p1_metrics, p1_rules, p1_model ở chế độ --check (2.000 bootstrap, cùng seed) và so với file đã ghi."""
import numpy as np, pandas as pd, p1_common as c, p1_metrics, p1_rules, p1_model
def same(a, b, cols):
    return all(np.allclose(a[k].astype(float), b[k].astype(float), equal_nan=True, rtol=0, atol=1e-9) for k in cols)
D = c.build(); print("n toà", len(D), "CP0", int(D.in_p1.sum()))
M = p1_metrics.run(c.NBOOT, check=True, D=D); F = pd.read_csv(c.P1 / "metrics_seen.csv", comment="#"); print("metrics khớp:", same(M, F, ["value", "lo", "hi"]))
R = p1_rules.run(c.NBOOT, check=True); F = pd.read_csv(c.P1 / "rules_seen.csv", comment="#"); print("rules khớp:", same(R, F, ["value", "lo", "hi"]))
C = p1_model.main(c.NBOOT, True); F = pd.read_csv(c.P1 / "calibration.csv", comment="#"); print("calibration khớp:", same(C, F, ["obs", "pred", "bias", "bias_lo", "bias_hi"]))
