"""N09 P2b A2 — kiểm đầu vào tập xác nhận. CHỈ kiểm tên file, sự tồn tại của SOURCES.txt và băm SHA-256 từng file
(đọc byte để băm; KHÔNG phân tích nội dung, không đếm dòng, không xem cột). Ghi P2/inputs_check.csv.
Kiểm thêm: băm prereg P2 và băm run_h1_h6.py khớp RUN_LOCK_N09.md. Mã thoát 0 = đủ tập chính; 1 = thiếu."""
import hashlib, re, sys, time
from pathlib import Path
import pandas as pd

RAW = Path(r"D:\NEW60\_data\N09\raw"); P2 = Path(__file__).resolve().parent
MAIN = ["LL84_CY2022.csv", "LL84_CY2023.csv", "LL84_CY2024.csv"]; NEAR = ["LL84_CY2018.csv", "LL84_CY2019.csv"]
PREREG = "962b5b7a056b38f179e1d7ea6461ee0c25bc761314be68dee091c7aaf30cb052"; HASHTIME = "2026-12-03 10:25:39"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    rows = []; src = RAW / "SOURCES.txt"; srctxt = src.read_text(encoding="utf-8", errors="ignore") if src.exists() else ""
    for f in MAIN + NEAR:
        p = RAW / f; ex = p.exists()
        rows.append({"file": f, "vai trò": "chính (bắt buộc)" if f in MAIN else "phụ (nên có)", "có file": ex,
                     "có dòng trong SOURCES.txt": (f in srctxt) if ex else False, "sha256": sha(p) if ex else "",
                     "giờ sửa file (mtime)": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime)) if ex else "",
                     "sau giờ băm prereg": (time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime)) > HASHTIME) if ex else ""})
    R = pd.DataFrame(rows); R.to_csv(P2 / "inputs_check.csv", index=False, encoding="utf-8")
    pre_ok = sha(P2 / "PREREG_P2_N09.md") == PREREG
    lock = (P2 / "RUN_LOCK_N09.md").read_text(encoding="utf-8") if (P2 / "RUN_LOCK_N09.md").exists() else ""
    m = re.search(r"run_h1_h6\.py`?\s*\|\s*`?([0-9a-f]{64})", lock); run_ok = bool(m) and m.group(1) == sha(P2 / "run_h1_h6.py")
    print(R.drop(columns="sha256").to_string()); print("SOURCES.txt:", "có" if src.exists() else "KHÔNG"); print("prereg băm khớp:", pre_ok, "| run_h1_h6.py khớp RUN_LOCK:", run_ok)
    miss = [f for f in MAIN if not (RAW / f).exists()] + ([] if src.exists() else ["SOURCES.txt"])
    nosrc = [f for f in MAIN if (RAW / f).exists() and f not in srctxt]
    if miss or nosrc or not pre_ok or not run_ok:
        print("CHƯA SẴN SÀNG. Thiếu:", miss or "—", "| chưa ghi SOURCES:", nosrc or "—"); return 1
    print("ĐỦ TẬP CHÍNH. Lệnh: python run_h1_h6.py --set main" + (" ; python run_h1_h6.py --set near" if all((RAW / f).exists() for f in NEAR) else "")); return 0


if __name__ == "__main__":
    sys.exit(main())
