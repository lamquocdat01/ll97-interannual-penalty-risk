# RUN LOCK — N09 P2b (khoá 2026-12-03 11:23:28 +0700, TRƯỚC khi có bất kỳ file tập xác nhận nào)
Prereg P2: `PREREG_P2_N09.md`, SHA-256 `962b5b7a056b38f179e1d7ea6461ee0c25bc761314be68dee091c7aaf30cb052` (băm 10:25:39).

**Lệnh, khi `check_inputs.py` trả mã 0:**
```
cd "D:\NEW60\02 Working\N09_LL97-compliance-interannual-uncertainty\P2"
D:\venvs\new60_n09\Scripts\python.exe check_inputs.py
D:\venvs\new60_n09\Scripts\python.exe run_h1_h6.py --set main      # chạy MỘT lần → P2\main\
D:\venvs\new60_n09\Scripts\python.exe run_h1_h6.py --set near      # nếu có CY2018–19 → P2\near\
```

## File bị khoá
| File | SHA-256 |
|---|---|
| `run_h1_h6.py` | `6d58a0a4943f2818fef6148d796adbb1fa60d133649be66ee43155fa94da0ccd` |
| `check_inputs.py` | `6a09a47af070fadd54a4b245e737b1ed27df68c9a8dd4151253458d0c4662d8a` |
| `code\p2_common.py` | `a8362e4f4e4294ed9f7fc519c499dbc78b50a77e1d6370b5bb6d16ee13e35e46` |
| `code\p1_common.py` | `b7a14e58a862a33e4f4d3a2f10408eb80f21cbc133bfe304818cfcca8aba0c85` |
| `code\p1_tail.py` | `d1cd232822ce9daff0cc037ae7e07c579ff66a01f548dd9d28c548ae3de325d1` |
| `code\p1_model.py` | `e3d88c4e88ea54fbac26c4e320099bcec4a8c346f2e3980475f235cbf43ee5ac` |
| `code\p1_rules.py` | `d8b0eccf5b89c560e84e6fcaf8871807125079e0bcff98f691666d3a38ba00a0` |
| `code\p0_pilot.py` | `bb9a3437349ea2a823b83464e20353c4b8bdfb34c685800b5b1b73bd5a3e0e4b` |
| `s0\limits_espm.csv` | `e778eac9b1fc1c88f515fc0ddb37a209aa7f6a239d0d82d06e70790fdc1e0c80` |
| `_data\N09\raw\cbl_cy25.xlsx` | `aa975f6be7d9e13647be2e7090eb677c294cb28443397cc144dcd1de430869ca` |
| `_data\N09\weather\GSOM_USW00094728.csv` | `a6085c7f8fad84044fe52e36557b4a962e194382bb79da78fa5eaa980ea3fce0` |

## Bằng chứng mã sẵn sàng (chạy thử, tập đã nhìn)
- **Tái lập panel P1:** `build_panel("seen")`, đường dữ liệu chung, cho 4.398 toà.
  - Khớp đúng chỉ số BBL, `I`, `L_mix`, GFA, nhãn đuôi, CBL, nhóm và cờ tự tải với `p1_common.build()`. Chênh lớn nhất ở `I` là 4,6·10⁻⁹.
- **`--set seen`** (2.000 lần bootstrap) → `dryrun_seen\`.
  - Số khớp số thăm dò trong prereg: H1 7,63; H4 −64,5 % / 0,955; H6 26,7; `t*_obs` 0,902; `t*_M0` 0,816; f 51,1 %.
  - Chênh nhỏ với P1 vì kết quả chính chỉ lấy toà > 50.000 ft²: còn 4.373 / 4.398 toà.
- **`--set csvtest`** → `selftest_csv\`.
  - Dữ liệu: CY2015–17 xuất ra CSV vào thư mục scratchpad, đổi sang tên cột kiểu Open Data mới (`NYC Borough, Block and Lot (BBL)`, `Property GFA - Self-Reported (ft²)`, điện tính bằng kWh).
  - Ra cùng số với `seen`; chênh ≤ 1,1·10⁻⁵, do đổi đơn vị kWh.
  - Thử thêm T = 2 (2016–17, gọi hàm, không lưu): chạy hết; H4 ra "CHƯA TÍNH (T < 3)".

## Quy tắc
- Sau khoá, chỉ được sửa `ROLES` (ánh xạ cột) trong `run_h1_h6.py`, và chỉ khi chạy `--set main` báo "THIẾU CỘT".
- Khi sửa: ghi vào `DEVIATIONS_N09.md`, băm lại và cập nhật bảng trên.
- Mọi sửa khác sau khi thấy số = lệch prereg.
