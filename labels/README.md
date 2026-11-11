# labels/ — nhãn chuẩn của đồ án cuối kỳ

Đây là **đáp án**, không phải dữ liệu. Log nằm ở `data/raw/`; các file dưới đây nói
mỗi cửa sổ đáp án đúng là gì, để module đo chấm được câu trả lời của hệ thống.

Toàn bộ thư mục này phải nằm trong git. Chúng nhỏ và là nguồn sự thật của mọi con số
trong báo cáo.

Phiên bản ATT&CK đã ghim: **enterprise-attack-20.1** (kho mitre-attack/attack-stix-data).

## manifest_evtx.csv — 266 cửa sổ, bộ EVTX-to-MITRE-Attack

Mỗi dòng một cửa sổ đánh giá. Script đo đọc file này.

- `technique` — đáp án đúng, đã quy về mã còn hiệu lực ở bản 20.1
- `technique_parent` — Technique cha, dùng cho chỉ số Family
- `tactic_hop_le` — Tactic hợp lệ theo STIX
- `tactic_folder` — Tactic ghi trong tên thư mục, **chỉ để truy nguồn**
- `tactic_khop` — `KHONG` ở 49 dòng: thư mục đã lỗi thời, lấy `tactic_hop_le`
- `split` — dev (31 dòng) / test (235 dòng). **Không sửa cột này.**

Cách chia: dev lấy một mẫu từ mỗi cặp (Tactic, Technique) có từ 3 mẫu trở lên;
phần còn lại vào test. 23 cặp chỉ có một mẫu nên không phân tầng đầy đủ được.

## test_set_sha256.txt

sha256 của danh sách id tập test. Tuần 7 khi mở tập test, tính lại và so với chuỗi này
để chứng minh tập test không bị sửa sau khi đã thấy kết quả.

## excluded.csv — 27 mục bị loại

15 tệp EVTX không đọc được bằng python-evtx, 12 tệp nằm ngoài cây TA/T nên không có nhãn.
Đưa vào phần hạn chế của báo cáo. Việc tùy chọn: thử evtx_dump để cứu 15 tệp hỏng.

## apt29_technique_map.csv — 57 tên -> mã ATT&CK

Bản đồ từ tên Technique trong emulation plan (ATT&CK bản 2020) sang mã hiện hành.
56/57 giải được bằng máy: 44 khớp tên trực tiếp, 6 qua quan hệ revoked-by, 7 qua tra
bản enterprise-attack-6.3 rồi chuyển mã. Loại 1 tên: Commonly Used Port (T1043) đã deprecated.
Cột `cach_giai` và `bang_chung` là bằng chứng cho phụ lục báo cáo.

## apt29_steps.csv — 50 bước tấn công

Đã có technique_ids. **Hai cột t_start / t_end còn trống** và là việc chặn cả nhánh APT29.

## apt29_steps_timing_DE_XUAT.csv — đề xuất của máy, CHƯA phải nhãn

Dò bằng dấu hiệu lệnh trong log. 23 bước mức cao, 1 trung bình, 8 thấp (lùi về trước
bước trước đó), 18 không tìm thấy.

Lưu ý khi soát:
- "cao" nghĩa là dấu hiệu đáng tin, KHÔNG phải thời gian đã đúng
- nhiều bước dùng chung một dấu hiệu nên nhận cùng khoảng thời gian; phải tách tay
- 8 dòng "thấp" vi phạm thứ tự bước, xem trước tiên
- Day 2 yếu hơn vì script PowerShell nạp thẳng vào bộ nhớ, tên không vào log;
  định vị bằng nội dung Event ID 4104, hoặc dùng bước trước/sau làm cận

Quy trình để có kappa: hai người mở file độc lập, tự điền cột `nguoi_duyet`
(đồng ý / sửa thành <thời gian> / không xác định được), không nhìn bài nhau,
rồi chạy 65_tinh_kappa.py trên hai bản.

## Đơn vị cửa sổ của APT29

Một máy trong một phút. Day 1 dài 33 phút với 196.081 bản ghi cho 136 cửa sổ;
Day 2 dài 39 phút với 587.286 bản ghi cho 155 cửa sổ. Tổng 291 cửa sổ,
trung vị khoảng 295 sự kiện mỗi cửa sổ. Day 1 làm dev, Day 2 làm test.
