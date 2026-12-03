# COLUMN MAP — N09 P2 (ghi TRƯỚC khi tính; 03-12-2026)
Prereg `P2\PREREG_P2_N09.md` mục 2 và 10.

## A. Tập xác nhận chính (NYC LL84 CY2022–24, CY2018–19)
**Chưa có file** trong `_data\N09\raw\` (kiểm 03-12-2026 sau khi băm prereg). Tên cột vẫn UNVERIFIED. Phần này sẽ được điền trước khi tính, khi có file.

## B. Dự phòng DOF — toà thành phố
**File:** `_data\N09\raw\dof\*.xlsx`, 8 file, tải 10:26 ngày 03-12-2026, sau giờ băm 10:25:39. SHA-256 ở `_data\N09\raw\dof\SOURCES.txt`.

**Cấu trúc:** một sheet `LL84`, giống nhau ở mọi file. Dòng tiêu đề là dòng có ô đầu = "Borough": dòng 3 ở các file 2018–2022, dòng 5 ở các file 2023–2025.

| Cột thật | Vai trò |
|---|---|
| `Borough`, `Block`, `Lot` | Ghép BBL 10 số = Borough (1) + Block (5, đệm 0) + Lot (4, đệm 0) |
| `BIN` | Mã toà; chỉ ghi kèm, không làm khoá |
| `Building` | Tên toà; không dùng |
| `Agency` | Cơ quan quản lý → **nhóm thay cho loại toà** (không có loại ESPM) |
| `Score *`, `Source EUI (kBtu/ft²)*`, `GHG Emissions Intensity (kgCO2e/ft²)*` dưới nhóm năm "2 0 1 0 *" | Năm gốc 2010; không dùng |
| `Score *` dưới nhóm năm của file | ENERGY STAR score; không dùng |
| `Source EUI (kBtu/ft²)*` dưới nhóm năm của file | Dùng cho bước lọc 7 (thay Site EUI) |
| `GHG Emissions Intensity (kgCO2e/ft²)*` dưới nhóm năm của file | **Đại lượng `I`** (thay cường độ LL97) |

**Không có trong file:**
- tiêu thụ tách theo nhiên liệu → dùng GHG/GFA do file báo (prereg mục 10, nhánh "nếu không");
- GFA;
- loại toà ESPM;
- Property Id.

Giá trị "Not Available" → thiếu.

**Năm dữ liệu:** tiêu đề chỉ ghi "New York City Government Building Energy Benchmarking Results: <năm>" và nhóm cột "2 0 x x". **Không xác định được đó là năm lịch (CY) hay năm báo cáo (CY + 1).** UNVERIFIED.
- Phép đối chiếu: Source EUI file "2018" so với LL84 CY2017 (1.734 BBL chung).
  - Chỉ 0,7 % khớp trong ±0,15; trung vị lệch tương đối 6,9 %.
  - File "2019" so với CY2017: 9,0 %.
- Không kết luận được, vì ESPM đổi hệ số source cho điện tháng 8-2018.
- **Hệ quả:** gọi năm theo nhãn file. Nếu năm dữ liệu = nhãn − 1, nhãn 2022 tương ứng CY2021. Để luôn bỏ được các cặp chạm CY2020–2021 dù năm là gì, **bỏ mọi cặp chạm nhãn 2020, 2021 hoặc 2022** (ghi ở mục Lệch prereg).

## C. Ánh xạ bộ lọc toà ổn định (prereg mục 10 → DOF)
| Bước prereg | Cách làm với DOF |
|---|---|
| 1. Có mặt đủ năm của khúc | Như prereg, theo BBL |
| 2. Bỏ nhóm BBL trùng trong năm | Như prereg. Nhiều BBL có nhiều BIN (khuôn viên), thường lặp cùng giá trị → bị bỏ cả nhóm |
| 3. Cùng loại toà | Thay bằng **cùng Agency** qua các năm |
| 4. GFA lệch ≤ 5 % | **Không áp được** (không có GFA) |
| 5–6. Nhiên liệu | Không áp được (không có nhiên liệu tách) |
| 7. Tiêu thụ > 0, EUI trong [p1, p99] | GHG intensity > 0 và Source EUI trong [p1, p99] theo (nhóm Agency, năm) |

**Các thành phần khác:**
- **Nhóm:** Agency có ≥ 30 toà sau lọc, còn lại "Khác" (thay "nhóm loại toà").
- **Quy tắc đuôi:**
  - cờ (c) nhiên liệu và (d) GFA không tính được → đặt "không";
  - (e) BBL trùng trong file thô → luôn bị lọc ở bước 2, nên = 0.
  - **Lớp lõi DOF** = bỏ nhãn a. Khác lớp lõi tư nhân (bỏ a, c, e).

## D. Bổ sung 03-12-2026, ghi TRƯỚC khi tính với file 2017
**File thứ 9:** `benchmarking/2017_energy_benchmarking_results.xlsx`.
- Tải lúc 10:5x (giờ ghi trong `SOURCES.txt` / `P2\fetch_log.csv`), sau giờ băm.
- Cấu trúc giống mục B; dòng tiêu đề ở dòng 3.

**Nhãn năm: đã kiểm, nhãn = năm lịch (CY).** Source EUI file nhãn 2017 so với LL84 CY2017, 1.829 BBL chung:
- 55,1 % khớp trong ±0,15;
- trung vị lệch tương đối 0,0.

So với CY2016: chỉ 3 BBL chung. Mục B để UNVERIFIED; nay thay bằng kết luận này.

**Cột GHG intensity của file nhãn 2022 bất thường** (`P2\dof_year_pairs.csv`):

| Cặp | Trung vị log r GHG | Trung vị log r Source EUI |
|---|---|---|
| 2021→22 | −0,42 | +0,07 |
| 2022→23 | +0,50 | −0,13 |

→ Giữ quy tắc bỏ mọi cặp chạm 2022 vì lý do chất lượng dữ liệu, không vì COVID.

**Khúc dùng:**
- **2017–19 (T = 3)** thay khúc 2018–19, đúng prereg "các năm ≤ 2019";
- **2023–25 (T = 3)**;
- 2022–25 (T = 4) chỉ là độ nhạy, đánh dấu không hợp lệ.

**T ≥ 4 thăm dò** (prereg mục 10): chuỗi 2017–21 (T = 5).
- Chỉ xét cực trị ở cặp 2017→18 và 2018→19.
- 2020 và 2021 chỉ dùng làm "năm sau" để phân a/b.
