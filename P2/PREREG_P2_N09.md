# PREREG P2 — N09 (ĐÓNG BĂNG; băm SHA-256 ở `P2\PREREG_P2_N09.sha256`) — 03-12-2026
> Nguồn: bản nháp `P1\PREREG_P2_DRAFT_N09.md`, sửa đúng các điểm của `CP1_DECISION_N09_20261203.md` (B1–B5, mục "lựa chọn còn mở").
> Mọi ngưỡng được đặt **sau** khi nhìn CY2015–2017 (tập thăm dò). Mỗi ngưỡng có lý do riêng.
> Băm **trước khi tải hoặc mở** bất kỳ file xác nhận nào (gồm cả file DOF). Sau khi băm không sửa; mọi lệch ghi "Lệch prereg" trong REPORT.
> Số tham chiếu thăm dò mới ở P2 (t*_obs, mốc tứ phân vị GFA, B5) tính trước khi băm: `code\p2_seen_ref.py` → `P2\seen_reference.csv`, `P2\seen_freq_curve.csv`.

## 1. Câu hỏi
Trên dữ liệu benchmarking NYC chưa nhìn:
- dao động năm-qua-năm của cường độ phát thải LL97 làm bao nhiêu toà Article 320 đổi trạng thái tuân thủ;
- bao nhiêu phần tiền phạt là "bất ngờ" (đến từ toà năm trước còn đạt);
- toà đang vượt tự quay về đạt với tần suất nào;
- biên an toàn và luật trung bình 2 năm có giữ được trên năm mới không.

## 2. Dữ liệu xác nhận
| Thứ tự | Tập | Cặp năm | Vai trò |
|---|---|---|---|
| 1 | NYC LL84 công bố, toà tư nhân, **CY2022, 2023, 2024** | 2022→23, 2023→24 (chồng 2023) | **Chính**, cùng thời kỳ LL97 |
| 2 | NYC LL84 **CY2018, 2019** | 2018→19 | Phụ, trước COVID |
| 3 | Dự phòng DOF toà thành phố (mục 10) | — | Chỉ E1/E2, D1 và H6 quanh ngưỡng giả định; không tính tiền phạt; không kết luận H1–H5 |

- Nguồn tập 1–2: NYC Open Data, việc tay (Export CSV), ghi `SOURCES.txt` + SHA-256 + giờ nhận. Không dùng Socrata API; không tải bằng script.
- **Tên cột dự kiến (UNVERIFIED tới khi có file):**
  - `BBL - 10 digits` / `NYC Borough, Block and Lot (BBL)`; `Property Id`;
  - `Primary Property Type - Self Selected`; `Largest/2nd/3rd Largest Property Use Type` và `… - Gross Floor Area (ft²)`;
  - `Self-Reported Gross Floor Area (ft²)`;
  - `Electricity Use - Grid Purchase (kBtu|kWh)`, `Natural Gas Use (kBtu)`, `District Steam Use (kBtu)`, `Fuel Oil #1/#2/#4 Use (kBtu)`, `Diesel #2 Use (kBtu)`, `Propane Use (kBtu)`, `Fuel Oil #5 & 6 Use (kBtu)`, `District Hot/Chilled Water Use (kBtu)`;
  - `Site EUI (kBtu/ft²)`, `Weather Normalized Site EUI (kBtu/ft²)`.
- **Quy định:** ánh xạ cột (tên thật ↔ vai trò) ghi vào `P2\COLUMN_MAP.md` **trước** khi tính bất kỳ đại lượng nào. Sai tên → ánh xạ theo nghĩa, ghi lý do.

## 3. Bộ lọc toà ổn định (như S0, áp trên từng khúc năm liền: 2022–24; 2018–19)
1. Có mặt đủ các năm của khúc.
2. Bỏ cả nhóm BBL trùng trong năm.
3. Cùng loại toà chính.
4. GFA lệch ≤ 5 %.
5. Bỏ toà dùng nhiên liệu chưa có hệ số (#5&6, DHW, DCW).
6. Cùng tập nhiên liệu (bỏ nếu nhiên liệu xuất hiện/biến mất chiếm > 5 % phát thải).
7. Tiêu thụ > 0 và Site EUI trong [p1, p99] theo (loại, năm).

Ghi số toà sau từng bước.

**Phạm vi:**
- Gắn lộ trình CBL CY2025 (`cbl_cy25.xlsx`). Tiền phạt kỳ 2024–29 trên **CP0**; kỳ 2030–34 trên **CP0 + CP1**. Art. 321 và CP2 báo riêng (E1/E2).
- **Nhóm 25.000–50.000 ft²** (chỉ có từ CY2018):
  - kết quả chính trên **> 50.000 ft²**, để so được với tập thăm dò;
  - nhóm 25–50 nghìn **báo riêng**, cùng định nghĩa (CP1 mục 9.5);
  - gộp cả hai là phân tích phụ.
- Giới hạn `L_mix` theo diện tích 3 loại lớn nhất (như P1).

## 4. Định nghĩa (giữ nguyên P1, `P1\METRICS_N09.md`)
- I, L, trạng thái, tiền phạt (268 USD/tCO2e).
- **Lớp lõi:** bỏ nhãn a, c, e theo `P1\TAIL_RULES_N09.md`, áp trên từng khúc năm liền.
- D1 (đổi trạng thái quan sát, thô); D3obs (phần tiền phạt bất ngờ quan sát).
- **Xác suất chuyển có điều kiện** (CP1 mục 9.2, B1): P(vượt năm sau ∣ đang đạt) và P(đạt năm sau ∣ đang vượt), thô, gộp các cặp của khúc.
- D2 / D3 mô hình (M0 ước trên 2015–17): chỉ vai phụ. D4: phụ lục.
- Bootstrap theo toà 2.000 lần, seed 20261203.

## 5. Giả thuyết và ngưỡng (đánh giá trên tập xác nhận chính; CY2018–19 báo song song)
| # | Đại lượng | Ngưỡng "đạt" | Số thăm dò 2015–17 (không dùng để tinh chỉnh) | Lý do ngưỡng |
|---|---|---|---|---|
| H1 | D1 thô, lớp lõi, CP0, kỳ 2024–29: % toà đổi trạng thái mỗi cặp | **≥ 3 %**, cận dưới CI 95 % > 1,5 % | 7,6 [6,7; 8,5] | 3 % của khoảng 14.500 toà CP0 là khoảng 400 toà/năm, tức cỡ số toà vượt thật năm 2024 (470). Dưới mức đó, "đổi trạng thái do dao động" là hiện tượng biên. Ngưỡng bằng khoảng 40 % số thăm dò |
| H2 | **D3obs lớp lõi** (phần tiền phạt bất ngờ quan sát) | **≥ 3 % ở ít nhất một kỳ** | 6,1 [4,1; 9,1] (2024–29); 2,1 [1,6; 2,7] (2030–34) | 3 % là mức một khoản dự phòng ngân sách không còn bỏ qua được. **Ngưỡng đặt sau khi thấy số thăm dò 6,1 % [4,1; 9,1]; D3obs được báo như ước lượng kèm CI, không chỉ đạt/không đạt** |
| H3a | Calibration ngoài mẫu M0 (ước trên 2015–17, dự báo cặp xác nhận): sai lệch TB p_i − tần suất đổi trạng thái thật (bỏ xu hướng chung) | \|sai lệch\| ≤ 2 điểm % ở mọi cặp chính | +0,9 / −0,7 (kỳ 1); −0,1 / −1,2 (kỳ 2) | Giữ ngưỡng G1. 2 điểm % là khoảng 25 % tần suất đổi trạng thái |
| H3b | Kiểm dự báo D3 của M0: D3obs nằm trong khoảng 5–95 % mô phỏng | Đạt / không đạt | **Không đạt kỳ 1** (D3obs dưới p5) | Ghi trước kỳ vọng **không đạt** ở kỳ 1. Nếu không đạt, D3 mô hình **không** được báo làm số chính |
| H4 | Luật TB 2 năm so luật 1 năm, lớp lõi, kỳ 2024–29 (chuyển giữa hai lần xét liền, 2023 → 2024 trên 2022–24) | D3obs giảm **≥ 30 % (tương đối)** và tổng tiền phạt đổi ≤ ±10 % | D3obs 7,9 → 2,8 (−64 %); tổng tiền phạt 0,96 | 30 % là mức thay đổi luật đáng bàn. Ngưỡng bằng khoảng một nửa mức giảm đã thấy |
| H5 | Biên an toàn, multifamily, luật 1 năm, α = 10 %, lớp lõi, ước trên 2015–17. **Kết luận theo `t*_obs`**; `t*` của M0 (có cú sốc chung β = 1,0) kiểm song song. Trên tập xác nhận, toà multifamily có `I_t/L ∈ [t − 0,03; t]` (t = `t*_obs` hoặc `t*_M0`) | P(vượt năm sau) quan sát **≤ 10 %** (đạt); 10–15 % (đạt một phần); > 15 % (không đạt) | `t*_obs` = 0,902 [0,882; 0,938]; `t*_M0` (β = 1,0) = 0,816 | Đây là đúng lời hứa của biên an toàn. Băng **± 0,03 cố định**; nếu băng có < 100 quan sát (toà × cặp) thì nới thành **0,05** (ghi trước) |
| **H6** (mới, B1) | **P(đạt năm sau ∣ đang vượt)**, thô, lớp lõi, CP0, kỳ 2024–29; báo kèm P(vượt năm sau ∣ đang đạt) | **≥ 15 %**, cận dưới CI 95 % > 10 % | 26,2 [22,8; 29,8] (P1 `metrics_seen.csv`, D1 thô lõi; kèm P(vượt ∣ đạt) = 3,9 [3,2; 4,5]) | Từ 15 % trở lên, cứ khoảng bảy toà vi phạm có một toà tự hết vi phạm. Mức đó đủ làm lệch đánh giá tác động chính sách dựa trên "khoảng cách tuân thủ ban đầu". Ghi chú: CP1 dẫn 24,7 % là số của bản calibration (đích đã bỏ xu hướng, toàn phân phối), không phải định nghĩa H6 |

### 5a. Biên an toàn chính dựa trên tần suất (B2)
- **Đường tần suất:** tỉ lệ vượt năm sau theo `x = I_t/L`.
  - Bin 0,02 trên [0,60; 1,00]; gộp các cặp của khúc; dữ liệu thô.
  - Làm trơn bằng **hồi quy đơn điệu không giảm** có trọng số n (PAV).
- **`t*_obs`:** điểm đường PAV đạt 10 %, nội suy tuyến tính giữa tâm bin. Nếu đường đã ≥ 10 % ở bin đầu, ghi "≤ 0,60". Mã `code\p2_common.py`.
- **Số thăm dò** (`seen_reference.csv`, kỳ 2024–29):
  - CP0 toàn 0,896; CP0 lõi 0,905;
  - **multifamily lõi 0,902 [0,882; 0,938]**; multifamily toàn 0,898.
  - Kỳ 2030–34: ≤ 0,60 (đường đã ≥ 10 % từ bin đầu).
- `t*` của M0 báo bên cạnh, theo `P1\rules_seen.csv`: multifamily lõi 1 năm α = 10 % = 0,867 (không cú sốc chung) / 0,816 (β = 1,0).

### 5b. Phân tầng quy mô (B5)
- D1, D3obs, H6 (và P(vượt ∣ đạt)) báo theo **tứ phân vị GFA**.
- Mốc lấy từ panel 2015–17 (4.398 toà, GFA tự khai 2017): **p25 = 68.220,75 ft²; p50 = 98.616,5 ft²; p75 = 164.640 ft²** (Q1 ≤ p25 < Q2 ≤ p50 < Q3 ≤ p75 < Q4). Áp cùng mốc cho tập xác nhận.
- Số thăm dò (lõi, CP0, kỳ 2024–29; `seen_reference.csv`):

| | Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|
| D1 | 9,5 | 7,5 | 6,9 | 6,8 |
| D3obs | 14,3 | 14,7 | 11,3 | 3,0 |
| H6 | 24,2 | 25,6 | 23,9 | 30,9 |

- Mô tả, không kiểm định. Nêu hệ quả phân bổ nếu rủi ro bất ngờ dồn vào toà nhỏ.

**Luật xét lại G2** (theo CP1):
- H2 không đạt ở **cả hai** kỳ → vòng mở lối.
- H1 không đạt → chuyển trục sang "kiểm toán dữ liệu khai báo và thiết kế luật". Không đóng đề tài.
- **H4 không đạt → bỏ khuyến nghị về luật trung bình 2 năm khỏi abstract.**

## 6. Độ nhạy bắt buộc (báo H1, H2, H4, H6)
- Dải bền ±1,96σ (D4).
- Chỉ nhiên liệu tự tải: điện + gas; và điện + gas + steam.
- Bỏ văn phòng (dư âm COVID 2022–23).
- Ngưỡng GFA 2 / 5 / 10 %.
- Giới hạn "một loại chính" thay `L_mix`.
- Lớp toàn phân phối.
- Nhóm 25–50 nghìn ft².

## 7. Phân tích phụ
- **So số thật CY2024** (DOB, *Local Law 97: 2024 Compliance and Reporting Rates*, tr. 5, `99 Ref\N09\NYC_LL97_yr1_report.pdf`): 10.437 toà nộp; **470 vượt (5 %)**; **149 vượt dưới 10 % giới hạn (32 % số toà vượt)**.
  - Tập xác nhận CY2024: % CP0 vượt và % trong số đó vượt < 10 %, so với 5 % / 32 %.
  - Lệch lớn → ghi là khác biệt giữa dữ liệu LL84 công bố và báo cáo LL97 (RDP, điều chỉnh §320.7–9), không sửa định nghĩa.
- **Cú sốc chung:** ước lại β trên 5 cặp (2015–17 + xác nhận), thêm CDD cho office. β ước lại **chỉ báo**; H5 dùng β = 1,0 cố định (CP1 mục 9.4). Báo t* có/không cú sốc.
- **Luật TB 3 năm:** chỉ tính được trên 2022–24 (một lần xét, mean(22,23,24)). Chỉ báo mô tả, không kiểm định.
- **Quy tắc đuôi trên 2022–24** (T = 3): % ca f so với T = 3 thăm dò.
- **Không dùng 2017 (đã nhìn) làm năm đầu** cho luật TB 2 năm trên 2018–19 (CP1 mục 9.6).

## 8. Báo cáo bắt buộc
- Mọi số kèm n và CI.
- Bảng giả thuyết đạt / không đạt nguyên văn.
- Kết quả âm báo như kết quả dương.
- Hình + CSV:
  - đường tần suất vượt theo `I/L` (thăm dò so với xác nhận);
  - D3obs theo luật;
  - xác suất chuyển theo tứ phân vị GFA;
  - reliability của M0.

## 9. Lựa chọn đã chốt ở CP1
1. H2 = 3 % (B3).
2. Đại lượng chính: D1 + D3obs + xác suất chuyển có điều kiện.
3. Tần suất quan sát là chính, M0 phụ; không mở M4.
4. β = 1,0 cố định cho H5; β ước lại chỉ báo.
5. Nhóm 25–50 nghìn ft² báo riêng.
6. Không dùng 2017 làm năm đầu.
7. Băng H5 cố định ± 0,03; nới 0,05 nếu n < 100.

## 10. Dự phòng: toà thành phố (DOF) (B4)
**Nguồn:**
- Các Excel "annual LL84 municipal report" trên https://www.nyc.gov/site/finance/property/nyc-energy-benchmarking-report.page (`/assets/finance/downloads/pdf/<yy>pdf/…xlsx`).
- Tải **sau** khi băm prereg, robots cho phép, ≥ 2 s giữa hai request, vào `_data\N09\raw\dof\`, ghi `SOURCES.txt` + SHA-256.
- Năm dữ liệu (CY) xác định từ cột hoặc tiêu đề trong file, ghi vào `P2\COLUMN_MAP.md` (phần DOF) trước khi tính.

**Quần thể:** toà thuộc sở hữu/vận hành thành phố. Không thuộc tiền phạt Article 320 (LL97 CP4). **Không thay cho tập chính.**

**Đại lượng cường độ:**
- Nếu file có tiêu thụ tách theo nhiên liệu: `I` = cường độ LL97 kỳ 2024–29 như P1.
- Nếu không: `I` = tổng GHG báo trong file / GFA, ghi rõ là đại lượng khác.

**Bộ lọc toà ổn định:**
- Như mục 3, bước 1–4 và 7 (khoá ghép: BBL, nếu không có thì Property Id; ghi trong COLUMN_MAP).
- Bước 5–6 chỉ áp nếu có nhiên liệu tách.

**Cặp năm:** bỏ mọi cặp chạm 2020 hoặc 2021. Khúc liền dùng được: các năm ≤ 2019 và các năm ≥ 2022 có trong file.

**Đại lượng tính:**
- **Phân phối tỉ số năm kề:**
  - `log r` đã trừ trung vị theo (nhóm loại toà n ≥ 30, còn lại "Khác" × cặp);
  - σ bền = 1,4826·MAD; phân vị 2,5 / 97,5 %;
  - % cặp ngoài ±1,96σ.
  - So với panel tư nhân 2015–17 (σ bền multifamily 0,082; office 0,080; `P1\model_checks.csv`).
- **Quy tắc đuôi** (`P1\TAIL_RULES_N09.md`):
  - chạy trên từng khúc liền không chạm 2020–21;
  - nếu có khúc ≥ 4 năm thì đó là kết quả T ≥ 4;
  - nếu không có khúc nào ≥ 4 năm mà không chạm 2020–21: báo T = 3 cho từng khúc, và báo **thăm dò** T ≥ 4 trên chuỗi liền dài nhất có chứa 2020–21, ghi rõ năm COVID chỉ dùng làm "năm sau" để phân a/b;
  - so % ca f với 51,1 % của panel tư nhân (T = 3).
- **Ngưỡng giả định** `L_hyp` = **phân vị 85 của `I` theo nhóm loại toà ở năm đầu của mỗi khúc**. Đây là ngưỡng giả định, **không phải giới hạn LL97**.
  - **D1** quanh `L_hyp`: % đổi trạng thái mỗi cặp.
  - **H6-DOF:** P(dưới `L_hyp` năm sau ∣ đang trên), kèm P(trên ∣ đang dưới). Mô tả, CI bootstrap, **không kiểm định H1–H5**.
- Không tính tiền phạt; không D3.
- **Đầu ra:** `P2\dof_ratios.csv`, `P2\dof_tail.csv`, `P2\dof_flips.csv`.
