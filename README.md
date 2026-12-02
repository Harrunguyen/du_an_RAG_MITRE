# Trợ lý AI phân tích nhật ký và ánh xạ MITRE ATT&CK

Hệ thống RAG chạy hoàn toàn cục bộ, ánh xạ cửa sổ nhật ký sự kiện Windows sang
kỹ thuật tấn công trong MITRE ATT&CK.

Dự án công nghệ thông tin — Khoa Công nghệ thông tin, Trường Đại học Tôn Đức Thắng.
Nguyễn Thanh Phú (52300238), Đặng Lâm Anh Vũ (52300270). GVHD: PGS.TS Trương Đình Tú.

Nhật ký thực nghiệm đầy đủ, ghi theo ngày kèm cả kết quả âm: [`docs/README.md`](docs/README.md).

---

## 1. Tập dữ liệu

| | |
|---|---|
| Nguồn | [EVTX-to-MITRE-Attack](https://github.com/mdecrevoisier/EVTX-to-MITRE-Attack) |
| Quy mô | 266 cửa sổ, 62 Technique, nhật ký sự kiện Windows |
| Chia tập | 81 phát triển / 185 kiểm tra, phân tầng theo Technique, hạt giống 20261111 |
| Khoá tập kiểm tra | sha256 `187ffbdfe95e181fc47021819122863286c3208e66c502eef750d89f35eefdeb` |
| Kho tri thức | ATT&CK `enterprise-attack-20.1`, ghim sha256 `539a843a7b53ed97…` |
| Số Technique còn hiệu lực | 706, trong đó 479 sub-technique |

Mỗi Technique được dựng thành một đoạn tri thức gồm mã, tên, Tactic, nền tảng,
nguồn dữ liệu, mô tả và hướng dẫn phát hiện. Từ bản ATT&CK 17 trở đi phần phát
hiện đã chuyển ra khỏi `attack-pattern`, nên kho đọc thêm 708 đối tượng
`x-mitre-detection-strategy` và 1.773 đối tượng `x-mitre-analytic`.

### Bốn kênh rò rỉ nhãn đã tìm và chặn

Trước khi đo bất kỳ con số nào, dữ liệu được quét tìm những chỗ đáp án nằm sẵn
trong đầu vào:

| Kênh | Số cửa sổ |
|---|---|
| Trường `RuleName` của Sysmon mang sẵn `technique_id=` | 16 / 266 |
| Mã ATT&CK nằm trong dòng lệnh | 18 / 266 |
| URL trỏ về chính kho chứa bộ dữ liệu | 1 / 266 |
| Token trong tên tệp | đường cơ sở B5 đạt 29,5% macro — không hợp lệ |

Sau khi lọc: 0 rò rỉ trên cả 266 cửa sổ. Tên Technique xuất hiện nguyên văn
trong log (3/266) **không** bị chặn, vì nhiều tên là từ tiếng Anh thông thường
và chặn chúng là phá chính tín hiệu thật.

Dữ liệu không nằm trong kho mã (xem `.gitignore`); dựng lại bằng:

```bash
python -m src.kb.fetch_attack    # tải bản STIX đã ghim, đối chiếu sha256
python -m src.kb.build           # dựng 706 đoạn tri thức
```

---

## 2. Kiến trúc hệ thống

```
Nhật ký EVTX
    → chuẩn hoá, cắt cửa sổ sự kiện
    → lọc rò rỉ nhãn
    → truy xuất BM25 trên 706 Technique  →  20 ứng viên
    → lời nhắc kèm bằng chứng
    → qwen2.5:7b (Ollama, temperature 0, num_ctx 8192, lược đồ JSON)
    → ràng buộc bằng chứng: loại mọi mã ngoài danh sách ứng viên
    → kết quả JSON
```

Điểm thiết kế đáng nói là **ràng buộc bằng chứng** (`src/generate/ground.py`).
Một mã đúng nhưng không có trong danh sách ứng viên vẫn bị loại, vì nó đến từ
trí nhớ sẵn có của mô hình chứ không từ bằng chứng được truy xuất. Không có
ràng buộc đó thì phép so sánh "có truy xuất" với "không truy xuất" mất ý nghĩa.

| Thành phần | Ghi chú |
|---|---|
| `src/normalize/` | Đọc EVTX bằng `python-evtx`, cắt cửa sổ, lọc rò rỉ |
| `src/kb/` | Dựng kho tri thức từ bản STIX đã ghim |
| `src/retrieve/bm25.py` | BM25 tự cài, khoảng 60 dòng, không thêm phụ thuộc |
| `src/generate/` | Lời nhắc, gọi Ollama, ràng buộc bằng chứng |
| `src/measure/` | Đường cơ sở, đo truy xuất, kiểm định thống kê |
| `src/run.py` | Một điểm vào duy nhất cho mọi lượt chạy |
| `configs/*.yaml` | Khác biệt giữa các cấu hình nằm trong tệp, không nằm trong mã |

Chạy hoàn toàn trên CPU, máy 15,25 GB RAM, không GPU.

```bash
python -m src.run --help
python -m src.run --kiem-sha                                        # đối chiếu khoá tập kiểm tra
python -m src.run --config configs/B20.yaml --split dev --limit 2 --seed 99
python -m src.measure.baselines                                     # đường cơ sở tầm thường
python -m src.measure.retrieval dev                                 # đo khâu truy xuất
python -m src.giao_dien                                             # giao diện demo, cổng 8000
python -m pytest tests -q                                           # 23 kiểm thử
```

---

## 3. Kết quả

185 cửa sổ kiểm tra, ba lượt chạy mỗi cấu hình, 0 lỗi. Mức Technique cha là số chính.

| Chỉ số | A — không truy xuất | B′-20 — có truy xuất |
|---|---|---|
| Technique cha, micro | 2,16% | **29,19%** |
| Technique cha, macro | 2,15% | 18,25% |
| Mã chính xác, micro | 1,08% | 14,59% |
| Mức Tactic, micro | 15,68% | **43,24%** |
| Mã ATT&CK không dùng được | 3,2% | 0,0% |
| Dự đoán phổ biến nhất chiếm | T1059 — 81,8% | T1685.001 — 20,5% |
| Trả về rỗng (nói "không biết") | 0 | 5 cửa sổ, 2 trong đó đúng |
| Lặp lại y hệt qua ba lượt | 183/185 | 184/185 |
| Độ trễ trung vị | 23 giây | 68 giây |

McNemar chính xác theo cặp, mức Technique cha: B′-20 đúng thêm 54 cửa sổ, sai
thêm 4, **p = 3,17 × 10⁻¹²**. Ở mức Tactic: đúng thêm 67, sai thêm 16,
p = 1,39 × 10⁻⁸.

### Không đạt ngưỡng đã đăng ký

Ngưỡng **25,3% macro** được chốt ngày 11/11/2026, ghi vào
`labels/cau_hinh_da_khoa.md` và commit **trước khi** mở tập kiểm tra. Hệ thống
đạt **18,25%**. Không đạt, và không nới ngưỡng.

Ngưỡng lấy từ đường cơ sở hợp lệ mạnh nhất (B4 — Event ID kết hợp Provider,
1-NN, 15,3% macro) cộng 10 điểm.

### Phân rã lỗi theo khâu

| | Tỉ lệ |
|---|---|
| Mã đúng nằm trong 20 ứng viên (trần do khâu truy xuất) | 62,2% (115/185) |
| Trong đó mô hình chọn đúng (tỉ lệ chuyển đổi) | 47,0% |
| Hệ thống trả lời đúng | 29,2% (54/185) |
| Mất ở khâu truy xuất | 37,8% |
| Mất ở khâu sinh | 33,0% |

Mất mát chia gần đều hai nửa, không bên nào áp đảo.

---

## 4. Đóng góp

Đóng góp của đề tài nằm ở **quy trình đo**, không ở độ chính xác. Một con số độ
chính xác tự nó không nói gì, vì nó phụ thuộc bốn quyết định thường không được
nêu: mức gộp nhãn, rò rỉ nhãn, đường cơ sở đối chiếu, và ngưỡng đạt được chọn
trước hay sau khi thấy kết quả.

Đề tài không phát minh các bước đo này — đăng ký ngưỡng trước, chặn rò rỉ, đo
đường cơ sở, bóc tách từng thành phần đều là thực hành chuẩn. Đóng góp hẹp hơn:
áp dụng chúng vào bài toán ánh xạ log sang ATT&CK, chỉ ra từng bước làm con số
đổi bao nhiêu, và công bố cả kết quả bất lợi.

### Quy trình đo

| Bước | Kết quả khi áp dụng |
|---|---|
| Khoá tập kiểm tra bằng sha256, đăng ký ngưỡng trước khi mở | Ngưỡng 25,3%; đạt 18,25%; báo cáo là không đạt |
| Tìm và chặn các kênh rò rỉ nhãn | Bốn kênh, chặn trước khi đo |
| Đo đường cơ sở tầm thường | Sáu đường cơ sở, cộng một cấu hình không truy xuất |
| Đo trần do khâu truy xuất đặt ra | 62,2% — giới hạn trên của mọi cải tiến khâu sinh |
| Đo tỉ lệ chuyển đổi của khâu sinh | 47,0%; tách được lỗi truy xuất khỏi lỗi sinh |
| Chạy lại nhiều lượt cùng tham số | 184/185 cửa sổ giống hệt |
| Đo riêng từng thành phần rồi quyết định giữ hay bỏ | Năm thành phần bị loại bỏ, kèm giá trị p |
| Báo cáo ở hai mức gộp nhãn, kèm mức Tactic | Mức cha 51 lớp, mã chính xác 62 lớp |
| Soát lại nhãn của những cửa sổ bị dự đoán sai | Ba cửa sổ có nhãn không khớp bằng chứng |

### Sáu hướng cải tiến đã đo — năm âm, một dương

| Hướng | Kết quả |
|---|---|
| Nhúng vector (nomic-embed-text) | Âm. 22–27% so với 56,8% của BM25, p = 0,00004 |
| Lọc theo Tactic | Âm ở mọi mức. hit@8 tăng đơn điệu tới n=15, mà n=15 là không lọc |
| Xếp hạng lại bằng Cross-encoder | Âm. Tốt nhất 54,3% so với 56,8%, p = 0,79, tốn hơn 300 lần thời gian |
| Đưa hướng dẫn phát hiện vào lời nhắc | Âm. Được 2 cửa sổ, mất 6, p = 0,2891 |
| Đánh trọng số theo trường | Âm. Tám biến thể, không biến thể nào có ý nghĩa |
| Kênh đối sánh Event ID riêng | **Dương ở k=8**: 44,9% → 50,8%, p = 0,0074. Nhưng chỉ +1,6 điểm ở k=20 |

Kênh Event ID không được đưa vào hệ thống chính thức vì lợi ích đầu-cuối ước
tính chỉ 0,8 điểm và nó là cấu hình hậu nghiệm, nghĩ ra sau khi đã mở tập kiểm tra.

### Những phát hiện về bài toán, dùng lại được

- **Giới hạn nằm ở biểu diễn văn bản, không ở kho tri thức.** Cửa sổ `evtx-0008`
  ghi `at.exe`, đoạn ATT&CK tương ứng ghi `schtasks`; mã đúng xếp hạng 167/706.
  Bổ sung tài liệu vào kho không sửa được lỗi này.
- **Mức Tactic dùng được trong khi mức Technique thì chưa.** Tactic đúng có mặt
  trong 20 ứng viên ở 91,9% số cửa sổ, so với 62,2% ở mức Technique cha. Vai trò
  phù hợp hiện nay là thu hẹp phạm vi cho chuyên viên, không phải ánh xạ tự động.
- **Ba nhãn không khớp bằng chứng trong một bộ dữ liệu công khai.** Rõ nhất là
  `evtx-0006`: nhãn T1047 (WMI) nhưng chuỗi `wmi` xuất hiện 0 lần trong 1023 sự
  kiện; 960 sự kiện là EventID 5145.
- **Nhật ký dày hơn truy xuất kém hơn, không phải tốt hơn.** Trên 266 cửa sổ:
  67,5% ở nhóm một sự kiện xuống 38,9% ở nhóm trên sáu mươi sự kiện,
  Fisher p = 0,248.
- **Một bẫy đo khi nhãn có cấu trúc phân cấp.** hit@k tính trên danh sách đã gộp
  Technique cùng cha *trước khi cắt* cho 56,8% và 79,0%; tính trên danh sách thô
  mà lời nhắc thực sự nhận cho 53,1% và 67,9%. Chỉ cách thứ hai mới là trần của
  khâu sinh.
- **Một điểm dữ liệu ở đầu thấp của phổ tài nguyên.** Mô hình 7 tỉ tham số chạy
  hoàn toàn trên CPU, 15,25 GB RAM, không GPU — kèm mức kết quả đạt được.

### Tính tái lập

Mỗi tệp kết quả trong `results/` lưu kèm mã băm tệp cấu hình, mã commit, phiên
bản ATT&CK, tên mô hình và hạt giống. Mọi con số trong báo cáo dựng lại được từ
các tệp đó.
