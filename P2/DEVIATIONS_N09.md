# DEVIATIONS — N09 P2 (so với `PREREG_P2_N09.md`, SHA-256 962b5b7a…cb052)
Ghi trước khi chạy tập xác nhận chính. Phân loại:
- **L** = lệch thật so với chữ trong prereg;
- **C** = cách hiện thực một chỗ prereg chưa nói rõ; ngưỡng và định nghĩa giữ nguyên.

## A. Từ P2 (dự phòng DOF), đã báo trong `P2_REPORT_N09.md`
| # | Loại | Nội dung | Lý do |
|---|---|---|---|
| A1 | L | Bỏ mọi cặp chạm 2022 (prereg chỉ bỏ 2020–21) | Cột GHG intensity file DOF CY2022 bất thường: trung vị log r −0,42 rồi +0,50, trong khi Source EUI chỉ +0,07 / −0,13 |
| A2 | L | Agency thay loại toà. Bỏ bước lọc 4–6 và cờ c, d, e. Lớp lõi DOF = bỏ a. Lọc bằng Source EUI | File DOF không có GFA, loại ESPM hay nhiên liệu tách |
| A3 | C | Khúc ≤ 2019 thành 2017–19 (T = 3), vì tải thêm file 2017 sau Việc 2 ban đầu; bản 2018–19 bị ghi đè | Đúng chữ prereg "các năm ≤ 2019" |
| A4 | C | `L_hyp` tính lại trên mỗi mẫu bootstrap | Ngưỡng là phân vị của chính mẫu |

## B. Cách hiện thực trong `run_h1_h6.py` (khoá 11:23:28, trước khi có dữ liệu)
| # | Loại | Nội dung |
|---|---|---|
| B1 | C | GFA dùng tính tiền phạt và chia nhóm > 50k / 25–50k / tứ phân vị = GFA của **năm cuối khúc** (P1 dùng GFA 2017) |
| B2 | C | `L_mix` lấy từ 3 loại lớn nhất của năm cuối khúc. Loại ESPM cho giới hạn = loại chính; nếu loại chính không có trong bảng thì dùng loại lớn nhất (như S0) |
| B3 | C | **H3a:** M0 ước trên 2015–17, gộp 2 cặp, theo nhóm loại; nhóm không có trong tập thăm dò dùng phân phối gộp. Đánh giá trên toàn panel > 50k, cả hai kỳ, từng cặp xác nhận. ĐẠT nếu mọi \|bias\| ≤ 2. Bias theo chiều ghi ở `h3_details.csv`, không dùng để kết luận |
| B4 | C | **H3b:** gộp các cặp, đích đã bỏ xu hướng (như P1), tập tiền phạt CP0, 1.000 lần mô phỏng. Kết luận theo kỳ 2024–29; kỳ 2030–34 báo trong `h3_details.csv` |
| B5 | C | **H4:** chuyển 2023→2024. Luật 1 năm: trạng thái 2023 so với 2024. Luật TB 2 năm: TB(22, 23) so với TB(23, 24). Lõi CP0, kỳ 2024–29 |
| B6 | C | **H5:** quan sát = toà × cặp, multifamily lõi CP0. `t*_obs` và `t*_M0` tính lại từ 2015–17 trong chính lần chạy (0,902 / 0,816, khớp prereg). Băng nới 0,03 → 0,05 một lần nếu n < 100 |
| B7 | C | **So số thật CY2024:** báo hai mức. (i) Panel ổn định CP0, `L_mix`; (ii) mọi dòng CP0 của file năm cuối, trước lọc ổn định, giới hạn một loại |
| B8 | C | **Độ nhạy "dải bền ±1,96σ (D4)":** báo % toà và % tiền phạt CP0 lõi nằm trong dải ở năm cuối. Không đổi định nghĩa H |
| B9 | C | **β ước lại:** hồi quy qua gốc, trung vị log r thô (toàn panel, kỳ 2024–29) theo Δlog HDD năm lịch, trên các cặp 2015–17 + cặp xác nhận. Chỉ báo |
| B10 | C | Cờ (e) gồm BBL trùng **và** Property Id trùng trong file thô (như P0) |

## C. Mâu thuẫn chờ anh chọn (chưa chạy)
| # | Nội dung | Mã đang làm |
|---|---|---|
| C1 | `PROMPT_N09_P2b` B4 ghi "cặp 17→18, 18→19". Prereg §2 chỉ ghi cặp 2018→19 cho tập phụ, và §7/§9.6 ghi "không dùng 2017 (đã nhìn) làm năm đầu" | `--set near` = **chỉ 2018→19**, theo prereg. Thêm cặp 2017→18 = lệch prereg; cần anh duyệt |
