# docs/

## Kế hoạch đồ án cuối kỳ

Tài liệu kế hoạch đầy đủ là một Claude Doc, cập nhật liên tục:
https://claude.ai/artifact/XLwm2DRkETdDDFhM91PZgg

Nội dung: phạm vi và bài toán, hợp đồng đo lường, quy trình gán nhãn ba tầng,
hai nguồn dữ liệu, mốc tầm thường, kiến trúc mã nguồn, lộ trình 12 tuần.

## Những quyết định đã chốt (08/11/2026)

**Bài toán** thu hẹp còn ánh xạ Technique, bỏ phần phát hiện dương/âm.
Cả bốn lối đi tắt phát hiện ở Mục 4.7 bản giữa kỳ đều sinh ra từ lớp âm.

**Hai nguồn dữ liệu, hai vai trò, không trộn vào nhau:**
- EVTX-to-MITRE-Attack — bề rộng Technique. 266 cửa sổ, 62 Technique, 64 cặp.
- APT29 ATT&CK Evaluations — log dày và liên tục. 291 cửa sổ, trung vị 295 sự kiện.

**Phiên bản ATT&CK ghim:** enterprise-attack-20.1.
TA0005 nay tên Stealth, TA0112 Defense Impairment đã có. 706 Technique còn hiệu lực.

**Mốc tầm thường đã chạy trên bộ EVTX** (leave-one-out, 266 cửa sổ):
- nhãn hằng số: 11,3% micro / 1,6% macro
- 1-NN tập Event ID: 25,9% / 13,1%  <- mốc hợp lệ mạnh nhất
- 1-NN từ trong tên tệp: 57,9% / 35,2%  <- RÒ RỈ, phải chặn

**Hai ngưỡng đã chốt, không sửa sau khi thấy kết quả:**
- hệ thống phải đạt >= 23,1% macro trên tập test EVTX, p < 0,05
- bộ dữ liệu bị coi là quá dễ nếu một mốc hợp lệ đạt >= 50% macro

**Ba cổng chặn:** tuần 5 dữ liệu đạt, tuần 6 pipeline chạy đầu-cuối,
tuần 7 mở tập test (một lần duy nhất).

## Việc tiếp theo

1. git init và commit nguyên trạng (chưa làm - phải làm bằng tay, không làm qua Claude)
2. Điền hai cột thời gian trong labels/apt29_steps.csv, hai người soát độc lập
3. Chạy mốc tầm thường trên APT29, kèm mốc chỉ số thứ tự cửa sổ

## Cập nhật 11/11/2026 — đề tài chỉ còn một người thực hiện

Kế hoạch cuối kỳ đã viết lại cho một người. Bốn thay đổi:

1. **Bộ EVTX là bộ dữ liệu chính và bắt buộc.** APT29 chuyển thành tùy chọn,
   có điểm quyết định ở cuối tuần 8 (Cổng 3). Điều kiện để làm APT29: chương
   kết quả trên EVTX đã xong và còn ít nhất 3 tuần trước hạn nộp.
2. **Số cấu hình giảm từ bảy xuống bốn**: A (không RAG), B' (truy xuất phẳng),
   C' (truy xuất phân cấp), C0 (bỏ xếp hạng lại). 4 x 3 lần = 12 lượt chạy
   thay vì 42. Bỏ B'' và hai biến thể độ sâu dò vì câu hỏi độ sâu dò đã được
   trả lời dứt khoát ở giữa kỳ (p = 1,31e-3).
3. **Kappa chuyển từ inter-rater sang intra-rater.** Một người không tính được
   Cohen's kappa giữa hai người gán nhãn. Thay bằng test-retest: 50 cửa sổ,
   gán lượt 1 ở tuần 2 (labels/kappa_luot1.csv), lượt 2 ở tuần 8
   (labels/kappa_luot2.csv), lượt 2 xáo thứ tự dòng và không mở lại lượt 1.
   Trong báo cáo phải gọi đúng tên là đồng thuận nội bộ, không được viết thành
   đồng thuận giữa hai người, và phải ghi hạn chế: nó chứng minh tiêu chí gán
   nhãn đủ rõ để lặp lại, không chứng minh nhãn đúng.
4. **Lộ trình 11 tuần, làm tuần tự.** Số tuần là tương đối, cần neo vào hạn nộp
   thật. Nếu ngắn hơn thì cắt từ dưới lên: bỏ APT29 trước, rồi bớt cấu hình,
   tuyệt đối không bớt số lần lặp.

Kế hoạch đầy đủ: https://claude.ai/artifact/XLwm2DRkETdDDFhM91PZgg (mục 3.3 và 7)

## 11/11/2026 — đã dựng khung mã nguồn (tuần 1)

Toàn bộ là **file mới**, không sửa và không xoá script cũ nào.

### Chạy thử

```
pip install pyyaml                       # phụ thuộc duy nhất phát sinh
python tests/test_label_schema.py        # 10/10 xanh
python tests/test_no_path_leak.py        #  5/5 xanh
python -m src.run --kiem-sha             # đối chiếu sha256 tập test
python -m src.run --config configs/C.yaml --dataset evtx --split dev --seed 1
```

Lệnh cuối hiện dừng ở `NotImplementedError` vì khâu chuẩn hoá chưa viết — đúng
như dự kiến. Hai test chạy được ngay hôm nay, và `pytest tests/` cũng chạy được.

### Đã thêm

- `configs/A.yaml B.yaml C.yaml C0.yaml` — bốn cấu hình. Khác biệt giữa chúng
  nằm trong file, không nằm trong mã nguồn.
- `src/paths.py` `config.py` `schema.py` `leak.py` `attack.py` — năm module nền,
  viết đầy đủ.
- `src/run.py` — một entrypoint duy nhất.
- `src/kb/fetch_attack.py` — tải lại bản STIX đã ghim và đối chiếu sha256.
- Các module còn lại theo cây ở mục 6.4 kế hoạch: stub có docstring nói rõ việc
  gì thuộc tuần nào, và `raise NotImplementedError` chứ không trả về giá trị sai.
- `tests/test_label_schema.py`, `tests/test_no_path_leak.py`.

### Hai điều đáng ghi lại

**Bản STIX đã ghim trước đó không hề có trên máy.** Phần ánh xạ 57 tên ở mục 4.6
làm trong phiên làm việc, không để lại tệp nào. Nay đã tải về
`data/attack/enterprise-attack-20.1.json`, sha256 `539a843a7b53ed97…` trùng đúng
bản dùng ngày 08/11, ghi vào `labels/attack_version.txt`. File 55 MB nên nằm
trong `.gitignore`; tải lại bằng `python -m src.kb.fetch_attack`.

**Cổng 2 nay chặn bằng máy.** `python -m src.run --split test` từ chối chạy cho
đến khi tệp `labels/GATE2_DA_MO.txt` tồn tại. Đừng tạo tệp đó cho đến khi thật sự
qua Cổng 1. Lúc tạo, ghi vào đó ngày mở và lý do, rồi ghi thêm vào file này.

### Việc tiếp theo

1. `git init` và commit nguyên trạng (`.gitignore` đã loại `data/`, `results/`).
2. Viết `src/normalize/evtx.py`. Xong khâu này thì `test_no_path_leak.py` tự động
   chuyển từ bỏ qua sang kiểm đầu ra thật, không phải sửa test.

## 11/11/2026 (chiều) — khâu chuẩn hoá EVTX, và một kênh rò rỉ nhãn mới

### Bộ dữ liệu EVTX trước đó không có trên máy

Manifest tham chiếu 266 tệp `.evtx` nhưng thư mục dự án không có tệp nào. Đã tải
kho `mdecrevoisier/EVTX-to-MITRE-Attack` về `data/raw/evtx/`, ghim bằng sha256 của
zip trong `labels/evtx_dataset_version.txt`. Đối chiếu: **266/266 đường dẫn trong
manifest đều tồn tại**, 293 tệp `.evtx` tổng 78 MB, khớp đúng con số 266 + 27 loại
trừ đã ghi trước đây.

### Khâu chuẩn hoá

`src/normalize/evtx.py`, dùng `python-evtx` (thuần Python, không cần trình biên
dịch). Đọc được cả 266 cửa sổ, không tệp nào lỗi, không tệp nào ra rỗng. Độ dài
bản tóm tắt: trung vị 2.329 ký tự, nhỏ nhất 341, lớn nhất 12.934.

    pip install python-evtx

### Phát hiện: nhãn nằm ngay trong nội dung log, không liên quan tên tệp

Mục 5.1 trước đây mới chỉ đo được rò rỉ qua **tên tệp** (mốc B5, 35,2% macro).
Khi quét cả 266 cửa sổ sau khi chuẩn hoá, lộ ra ba kênh nữa nằm trong chính nội
dung sự kiện, mà mốc B5 không thể bắt được:

| Kênh | Số cửa sổ | Ví dụ |
| --- | ---: | --- |
| Trường `RuleName` của Sysmon mang sẵn chú thích | 16 / 266 (6,0%) | `RuleName=technique_id=T1047,technique_name=Windows Management Instrumentation` |
| Mã ATT&CK nằm trong dòng lệnh | 18 / 266 (6,8%) tổng | `.../atomic-red-team/master/atomics/T1197/T1197.md` |
| URL trỏ về chính kho chứa bộ dữ liệu | 1 / 266 | `.../mdecrevoisier/evtx-to-mitre-attack/blob/master/...` |

Nếu để nguyên, 6,8% số cửa sổ được đưa sẵn đáp án vào đầu vào. Đã lọc trong
`src/normalize/evtx.py` (hàm `loc_ro_ri`): xoá mọi mã `T####[.###]`, xoá trọn
trường chứa `technique_id=`/`technique_name=`, xoá tên kho dữ liệu. Quét lại cả
266 cửa sổ: **0 rò rỉ**.

### Hai chỗ test của tôi ban đầu chặn nhầm, đã sửa

1. **Tên Technique không còn bị coi là rò rỉ.** Nhiều tên Technique là từ tiếng
   Anh thông thường xuất hiện hợp pháp trong log: PowerShell, Proxy, Windows
   Management Instrumentation. Chặn chúng là phá chính tín hiệu thật. Nay chỉ
   đếm và báo cáo: **3/266 (1,1%)** cửa sổ có tên Technique xuất hiện nguyên văn.
   Con số này thuộc chương phân tích, không phải lỗi.
2. **`ID<số>` không còn bị chặn.** Đó là Windows Event ID — nội dung log hợp lệ,
   và là đặc trưng của mốc tầm thường B1 (13,1% macro). Chặn nó là chặn nhầm.
   Mã bị chặn nay chỉ còn `T####` và `TA####`, đối chiếu có ranh từ.

### Trạng thái test

`test_label_schema.py` 10/10 xanh, `test_no_path_leak.py` 5/5 xanh, và phép quét
đầy đủ 266 cửa sổ cho 0 rò rỉ.

## 11/11/2026 — đo lại mốc tầm thường bằng mã trong kho

`src/measure/baselines.py` nay là mã thật, không còn stub. Chạy:

    python -m src.measure.baselines

Kết quả trên 266 cửa sổ, 62 Technique:

| Mốc | micro | macro |
| --- | ---: | ---: |
| B0 hằng số (hợp lệ) | 11,3% | 1,6% |
| B1 tập Event ID (hợp lệ) | 25,9% | **13,1%** |
| B2 Channel (hợp lệ) | 5,6% | 5,1% |
| B3 Provider (hợp lệ) | 6,4% | 5,3% |
| B4 EventID + Provider (hợp lệ) | 25,9% | **13,2%** |
| B5 token tên tệp (KHÔNG hợp lệ) | 53,4% | 31,2% |

B0–B4 trùng đúng lần đo ngày 08/11. **B5 đổi từ 35,2% xuống 31,2%**: con số này
phụ thuộc luật tách token tên tệp, và luật trong kho (`[A-Za-z]{3,}|\d{3,}`) khác
luật dùng ở script rời hôm đó. Lấy 31,2% vì nó chạy lại được. Kết luận không đổi:
tên tệp vẫn mạnh gấp 2,4 lần mốc hợp lệ tốt nhất.

**Ngưỡng đạt cập nhật: 23,2% macro** (B4 13,2% cộng 10 điểm), thay cho 23,1%.

Thêm **B6 — đọc mã ATT&CK lộ trong nội dung**: phủ 18/266 cửa sổ (6,8%), đoán
đúng 5, chính xác 27,8% trên phần phủ. Thấp vì mã lộ thường là sub-technique khác
với nhãn, nhưng 6,8% số cửa sổ được nhắc bài vẫn không chấp nhận được, nên vẫn lọc.

Một chi tiết đã sửa khi viết: mốc tầm thường **không** giới hạn 60 sự kiện mỗi
cửa sổ. Mức 60 trong khâu chuẩn hoá là để vừa cửa sổ ngữ cảnh của mô hình; mốc
tầm thường đo thuộc tính của dữ liệu nên phải thấy hết. 18/266 cửa sổ (6,8%) có
hơn 60 sự kiện, và nếu cắt thì B1 lệch thành 13,5%.

## 11/11/2026 — kho tri thức ATT&CK, BM25, và số truy xuất đầu tiên

### Kho tri thức

`python -m src.kb.build` → `data/kb/attack_passages.jsonl`: **706 Technique còn
hiệu lực, trong đó 479 sub-technique**, trùng đúng con số ghi ở mục 2.6 kế hoạch.
Mỗi Technique một đoạn gồm mã, tên, Tactic, nền tảng, nguồn dữ liệu, mô tả và
phần phát hiện. Trung vị 1.392 ký tự. Thư mục `data/` nằm trong `.gitignore` vì
đây là dữ liệu dẫn xuất — dựng lại lúc nào cũng được từ bản STIX đã ghim.

### BM25 tự viết, không thêm phụ thuộc

`src/retrieve/bm25.py`, khoảng 60 dòng. Lập chỉ mục 706 đoạn mất 0,1 giây.

### Số truy xuất đầu tiên — chỉ BM25, chỉ tập dev (n=31)

Chưa có vector, chưa lọc Tactic, chưa xếp hạng lại.

| | mã đầy đủ | mức Technique cha |
| --- | --- | --- |
| hit@1 | 6,5% (KTC 95%: 1,8–20,7) | 19,4% (KTC 95%: 9,2–36,3) |
| hit@5 | 16,1% (KTC 95%: 7,1–32,6) | 48,4% (KTC 95%: 32,0–65,2) |
| hit@8 | 22,6% (KTC 95%: 11,4–39,8) | 51,6% (KTC 95%: 34,8–68,0) |
| hit@20 | 25,8% (KTC 95%: 13,7–43,2) | 74,2% (KTC 95%: 56,8–86,3) |
| MRR | 0,111 | 0,309 |

**Hit@8 là trần của khâu sinh.** Có ràng buộc grounding thì mô hình không thể trả
lời đúng một Technique không nằm trong danh sách ứng viên. Vậy với BM25 đơn thuần,
trần hiện tại là 51,6% ở mức Technique cha và 22,6% ở mã đầy đủ.

**Khoảng cách cha/con là phát hiện đáng chú ý.** Ở hit@8, mức cha 51,6% còn mã
đầy đủ chỉ 22,6%. Phân biệt sub-technique mới là phần khó, không phải tìm đúng
họ Technique.

### Hai vấn đề phương pháp cần quyết định

1. **Tập dev chỉ có 31 cửa sổ, quá nhỏ để chỉnh khâu truy xuất.** Khoảng tin cậy
   rộng ±17 điểm. Mọi lựa chọn siêu tham số dựa trên tập này đều là bằng chứng yếu.
2. **Chấm ở mức nào.** 44 nhãn wildcard đã quy về Technique cha, nên tập nhãn vốn
   đã pha hai mức. Cần chốt: chấm ở mã đầy đủ, ở mức cha, hay báo cáo cả hai.

### `src/measure/stats.py` đã viết thật

Wilson, McNemar chính xác, Fisher chính xác, Cohen's kappa, thang Landis & Koch.
Đã đối chiếu với giá trị đã biết: McNemar(10,2) p=0,0386; Fisher(8,2,1,9) p=0,0055;
Wilson(16,31) = 34,8–68,0.

## 11/11/2026 — chia lại tập, chốt mức chấm, đo lại

Hai quyết định đã chốt, thay cho hai câu hỏi ở phần trên.

### Chia lại tập dev/test: 31/235 → 81/185

`python -m src.chia_tap --ghi`. Phân tầng theo Technique, seed `20261111`.
Cả 62 Technique đều còn ít nhất một cửa sổ trong test nên macro tính được cho
mọi lớp; 40/62 Technique có mặt trong dev. sha256 mới:
`187ffbdfe95e181fc47021819122863286c3208e66c502eef750d89f35eefdeb`.
Lịch sử đầy đủ và lý do ở `labels/lich_su_chia_tap.md`.

Đổi được vì tập test chưa mở lần nào. **Sau Cổng 2 thì không được đổi nữa.**

### Mức chấm: báo cáo cả hai, mức Technique cha là số chính

| Mốc | macro, mã đầy đủ (62 lớp) | macro, Technique cha (51 lớp) |
| --- | ---: | ---: |
| B0 hằng số | 1,6% | 2,0% |
| B1 tập Event ID | 13,1% | 14,5% |
| B2 Channel | 5,1% | 6,8% |
| B3 Provider | 5,3% | 7,1% |
| **B4 EventID + Provider** | **13,2%** | **15,3%** |
| B5 token tên tệp (không hợp lệ) | 31,2% | 29,5% |

**Ngưỡng đạt: 25,3% macro ở mức Technique cha** (số chính), 23,2% ở mã đầy đủ.

### BM25 trên tập dev mới (n=81) — thay cho bảng n=31 ở trên

`python -m src.measure.retrieval dev`

| | mã đầy đủ | mức Technique cha |
| --- | --- | --- |
| hit@1 | 4,9% (KTC 95%: 1,9–12,0) | 16,0% (9,6–25,5) |
| hit@5 | 14,8% (8,7–24,1) | 40,7% (30,7–51,6) |
| **hit@8** | 16,0% (9,6–25,5) | **54,3% (43,5–64,7)** |
| hit@20 | 23,5% (15,6–33,8) | 75,3% (64,9–83,4) |
| MRR | 0,097 | 0,287 |

Khoảng tin cậy thu từ ±17 điểm xuống ±11 điểm. Hit@8 mức cha 54,3% là **trần
của khâu sinh**: có grounding thì mô hình không thể trả lời đúng một Technique
không nằm trong danh sách ứng viên.

### Bộ nhớ đệm đặc trưng

`doc_dac_trung()` đệm vào `data/kb/dac_trung_evtx.json`, tự bỏ đệm khi manifest
đổi. Rút đặc trưng từ 266 tệp `.evtx` mất 2 phút 28; đọc từ đệm mất 0,2 giây.

## 11/11/2026 — bộ lọc Tactic với n_tactics=2 đang làm hại, không giúp

Chạy: `python -c "from src.measure import retrieval as r; r.so_sanh('dev', bo_rerank=True)"`

Chỉ BM25, tắt xếp hạng lại, tập dev n=81, hit@8 ở mức Technique cha:

| Cấu hình | hit@8 cha | chọn đúng Tactic |
| --- | --- | --- |
| B′ phẳng | **54,3%** (43,5–64,7) | — |
| C′ phân cấp, n_tactics=2 | 35,8% (26,2–46,7) | 42,0% (31,8–52,8) |
| C0 phân cấp, không rerank | 35,8% | 42,0% |

McNemar chính xác theo cặp: phẳng hơn phân cấp ở 22 cửa sổ, kém ở 7, **p = 0,0081**.
Bộ lọc Tactic ở mức n_tactics=2 làm giảm chất lượng truy xuất một cách có ý nghĩa
thống kê.

Nguyên nhân nhìn thấy được: bước chọn Tactic chỉ đúng 42,0% số lần. Hơn một nửa
số cửa sổ bị loại mất Technique đúng ngay ở bước một, và không có đường quay lại.

### Quét n_tactics

| n_tactics | hit@8 cha | chọn đúng Tactic |
| ---: | --- | --- |
| 1 | 18,5% | 19,8% |
| 2 *(đang cấu hình)* | 35,8% | 42,0% |
| 3 | 42,0% | 53,1% |
| 4 | 49,4% | 66,7% |
| 5 | 53,1% | 76,5% |
| 6 | 54,3% | 86,4% |
| 8 | 58,0% | 90,1% |
| 15 *(bằng không lọc)* | 54,3% | 100% |

n_tactics=8 cho 58,0%, nhỉnh hơn phẳng 54,3%, nhưng McNemar **p = 0,5078** — chênh
lệch đó là nhiễu. Nói cách khác: lọc chặt thì hại, lọc lỏng thì vô ích.

Một phép kiểm tra tính nhất quán: n_tactics=15 (giữ cả 15 Tactic, tức không lọc
gì) cho đúng 54,3%, trùng khít cấu hình phẳng. Khung đo hoạt động đúng như mô tả.

### Giới hạn của kết luận này

Toàn bộ số trên dùng **BM25 để chọn Tactic**. Nhúng vector có thể làm bước chọn
Tactic tốt hơn, và khi đó điểm tối ưu của n_tactics sẽ khác. **Chưa đổi
`configs/C.yaml`**: phải chạy lại phép quét này sau khi có vector rồi mới chốt.
Nhưng n_tactics=2 như hiện nay thì đã rõ là không bảo vệ được.

## 11/11/2026 (tối) — kho thiếu hẳn phần phát hiện, và bốn kết quả âm

### Lỗi thật: kho tri thức thiếu toàn bộ hướng dẫn phát hiện

ATT&CK từ bản 17 trở đi đã chuyển phần phát hiện ra khỏi `attack-pattern`.
Trong bản 20.1, `x_mitre_detection` **rỗng ở cả 867/867 attack-pattern**. Nội dung
đó nay nằm ở hai loại đối tượng mới:

- `x-mitre-detection-strategy` — 708 đối tượng, nối tới Technique qua quan hệ
  `detects` (706 quan hệ);
- `x-mitre-analytic` — 1.773 đối tượng, mô tả cụ thể cách phát hiện, kèm
  `x_mitre_log_source_references` ghi rõ tên kênh log.

Đây đúng là phần văn bản có từ vựng gần log nhất, và kho của tôi đang bỏ qua nó.
Đã sửa: cả 706/706 đoạn nay có phần phát hiện, trung vị đoạn tăng 1.392 → 2.350
ký tự.

Hiệu quả đo được trên dev, BM25 phẳng, hit@8:

| kho | mã đầy đủ | mức Technique cha |
| --- | --- | --- |
| không có phần phát hiện | 16,0% | 54,3% |
| **có phần phát hiện** | **23,5%** | **56,8%** |

McNemar theo cặp: mức cha p = 0,7905; mã đầy đủ p = 0,0703. **Cả hai đều không
đạt p < 0,05.** Giữ phần phát hiện vì nó là nội dung đúng phải có, không phải vì
đã chứng minh được nó giúp. n=81 không đủ lực để bắt hiệu ứng nhỏ.

### Kết quả âm 1 — vector làm bước chọn Tactic TỆ ĐI

| | chọn đúng Tactic | hit@8 cha (phân cấp) |
| --- | --- | --- |
| BM25 | 42,0% | 35,8% |
| BM25 + vector (RRF) | 35,8% | 30,9% |

So với phẳng: p = 0,0081 (BM25) và **p = 0,0005** (có vector). Giả thuyết "vector
sẽ làm bước chọn Tactic khá lên" bị bác bỏ.

### Kết quả âm 2 — vài Technique hút gần như mọi truy vấn

Trong tập dev, xuất hiện ở top-8 của:

| Technique | tên | tỉ lệ |
| --- | --- | ---: |
| T1685 | Disable or Modify Tools | 87,7% |
| T1546 | Event Triggered Execution | 81,5% |
| T1110 | Brute Force | 74,1% |

Không phải do đoạn dài (1.721 / 1.341 / 1.754 so với trung vị 1.392). Soi điểm
BM25 thì thủ phạm là mấy từ khuôn: `event`, `security`, `microsoft`, `windows` —
phần lớn đến từ chính dòng tiêu đề mà khâu chuẩn hoá của tôi sinh ra.

### Kết quả âm 3 — bỏ từ khuôn khỏi truy vấn không giúp

| biến thể truy vấn | mã đầy đủ | mức cha | độ dài trung vị |
| --- | --- | --- | ---: |
| V1 nguyên văn | 23,5% | 56,8% | 2.195 |
| V2 bỏ khối tiêu đề | 23,5% | 53,1% | 1.993 |
| V3 chỉ dữ liệu sự kiện | 16,0% | 51,9% | 1.329 |
| V4 EventID + dữ liệu | 23,5% | 56,8% | 1.242 |

Không biến thể nào khác V1 có ý nghĩa (p từ 0,109 đến 1,000). Lý do: các từ hút
truy vấn cũng nằm trong chính trường dữ liệu sự kiện, không riêng dòng tiêu đề.

**Nhưng V4 đáng giữ vì lý do khác**: cùng độ chính xác với V1 mà ngắn hơn 43%.
Đó là tiết kiệm ngân sách ngữ cảnh (`num_ctx` 8192) và thời gian chạy, không phải
cải thiện độ chính xác. Ghi đúng như vậy trong báo cáo.

### Phân tích lỗi — chỗ đáng đầu tư nhất là xếp hạng lại

37/81 cửa sổ trượt hit@8 ở mức cha. Trong đó:

- **24 cửa sổ có nhãn đúng nằm trong top-50, ở thứ hạng 9–31.** Xếp hạng lại kéo
  được nhóm này. Trần nếu kéo được hết: **(44+24)/81 = 84,0%**.
- 13 cửa sổ (16%) nhãn đúng **không có trong top-50** — đây là sàn cứng của khâu
  truy xuất tầng một, Cross-encoder không cứu được.

Một giả thuyết hiển nhiên đã bị loại: **không phải do đầu vào nghèo**. Cửa sổ
trượt có trung vị 4 sự kiện và 2.329 ký tự, còn cửa sổ trúng có 3 sự kiện và
1.981 ký tự — nhóm trượt còn *nhiều* dữ liệu hơn.

T1021 Remote Services trượt 5/5. Không phải lỗi: log nói về Event ID 4688, 4778,
5142, PowerShell 4103/4104, còn đoạn kho nói "Remote Services" — không có từ nào
chung. Bốn trong năm trường hợp vẫn có T1021 ở hạng 9, 15, 19, 22.

**Kết luận hành động: Cross-encoder là bước tiếp theo đáng làm nhất**, vì có 24
cửa sổ nằm sẵn trong tầm với. Đây cũng là một trong ba câu hỏi bốn cấu hình được
dựng ra để trả lời.

### Lỗi đã sửa: khoá bộ đệm vector

`_khoa()` trước đây chỉ băm mã Technique, nên đổi nội dung đoạn mà đệm không tự
bỏ — sẽ dùng vector cũ cho đoạn mới. Nay băm cả nội dung. **Hệ quả: bộ đệm vector
hiện có đã hết hiệu lực, phải nhúng lại.**

## 11/11/2026 (khuya) — một lỗi của tôi, và vector thua BM25 rõ rệt

### Lỗi của tôi: lần chạy ghi "có vector" thực ra không dùng vector

Sau lần refactor thêm `q_vec`, hàm `so_sanh()` không truyền vector truy vấn, nên
`TruyXuat` lặng lẽ quay về BM25. Bảng kết quả in ra "co vector" là **sai nhãn**.
Dấu hiệu lẽ ra phải thấy ngay: chỉ số "chọn đúng Tactic" là 42,0%, đúng bằng con
số của BM25. Đã sửa; nay `so_sanh` đọc bộ đệm vector của từng cửa sổ và truyền
`q_vec` vào.

### Lỗi thứ hai: ném cả 697 ứng viên vào Cross-encoder

Cấu hình B′ có `probe_depth: 697`, nên bật rerank là xếp hạng lại toàn bộ kho.
Hậu quả đo được: hit@8 mức cha **56,8% → 14,8%**. Cross-encoder là bước tinh
chỉnh, không phải bước tìm. Đã thêm trường `rerank_depth: 50` vào cấu hình và
chỉ xếp lại nhóm đầu.

### Vector thua BM25, có ý nghĩa thống kê

Cấu hình phẳng B′, hit@8 mức Technique cha, tập dev n=81, tắt rerank:

| nguồn xếp hạng | hit@8 cha |
| --- | --- |
| **BM25** | **56,8%** (46/81) |
| vector (nomic-embed-text) | 27,2% (22/81) |
| RRF lai hai nguồn | 49,4% (40/81) |

- BM25 vs vector: BM25 hơn ở 29 cửa sổ, kém ở 5, **p = 0,00004**
- BM25 vs RRF lai: hơn ở 14, kém ở 8, p = 0,2863

Nghĩa là vector kém hơn hẳn, và trộn vào chỉ kéo BM25 xuống chứ không nâng lên.

### Nghi phạm số một: thiếu tiền tố nhiệm vụ

`nomic-embed-text` (v1.5) được huấn luyện **có tiền tố nhiệm vụ**:
`search_document:` cho tài liệu và `search_query:` cho truy vấn. Toàn bộ số đo ở
trên nhúng **không có tiền tố**, tức là dùng sai cách. Đây là cách giải thích
đơn giản nhất cho khoảng cách 56,8% so với 27,2%, và kiểm được bằng một lệnh.

Đã dựng sẵn A/B: hai chế độ ghi vào hai tệp đệm khác nhau (`vector_*.json` cho
không tiền tố, `vector_*_tt.json` cho có tiền tố) nên so được trực tiếp, không
phải nhúng đi nhúng lại. Mặc định nay là **có tiền tố**.

## 11/11/2026 (khuya, tiếp) — tiền tố nhiệm vụ không cứu được vector; bộ lọc Tactic không bao giờ giúp

### Giả thuyết tiền tố: bác bỏ

Cấu hình phẳng, hit@8 mức Technique cha, dev n=81, tắt rerank:

| nguồn | không tiền tố | **có tiền tố** |
| --- | --- | --- |
| BM25 | 56,8% | 56,8% |
| vector | 27,2% | **22,2%** |
| RRF lai | 49,4% | **42,0%** |

McNemar: vector có tiền tố so với không, hơn ở 2 cửa sổ, kém ở 6, p = 0,289.
RRF: hơn ở 2, kém ở 8, p = 0,109. Không khác biệt có ý nghĩa, và hướng thì
ngược với dự đoán của tôi.

Một sắc thái đáng ghi: tiền tố **có** giúp bước chọn Tactic (39,5% → 46,9% với
nguồn vector, 35,8% → 43,2% với RRF) nhưng không giúp bước tìm Technique. Tập
Tactic chỉ có 15 mục và đoạn văn của nó gần văn xuôi hơn, nên hợp với mô hình
nhúng hơn là log thô.

**Kết luận về vector trên bộ dữ liệu này: nomic-embed-text thua BM25 rõ rệt,
có hay không có tiền tố nhiệm vụ đều vậy.** Ba biến thể đã thử, BM25 thắng cả ba.

### Bộ lọc Tactic: không có giá trị nào của n_tactics vượt được cấu hình phẳng

Quét lại trên kho đã có phần phát hiện, nguồn BM25, dev n=81:

| n_tactics | hit@8 cha | chọn đúng Tactic |
| ---: | --- | --- |
| 1 | 19,8% | 19,8% |
| 2 *(đang cấu hình)* | 32,1% | 42,0% |
| 4 | 48,1% | 66,7% |
| 6 | 53,1% | 86,4% |
| 8 | 55,6% | 90,1% |
| 10 | 55,6% | 93,8% |
| **15 = không lọc** | **56,8%** | 100% |

Lần quét trước (kho chưa có phần phát hiện) n=8 còn nhỉnh hơn phẳng 3,7 điểm,
tuy không có ý nghĩa. Nay kho tốt hơn thì ưu thế đó biến mất hẳn: hit@8 tăng
**đơn điệu** tới tận n=15, và n=15 đúng bằng cấu hình phẳng.

**Nghĩa là bộ lọc Tactic không bao giờ giúp trên bộ dữ liệu này.** Càng lọc chặt
càng hại, và lọc lỏng nhất chính là không lọc. Đây là kết quả âm đối với một
trong những luận điểm thiết kế trung tâm của đồ án, và phải báo cáo đúng như vậy.

## 11/11/2026 (cuối) — Cross-encoder làm hại, và kết luận chung về khâu truy xuất

### Cross-encoder: hại, và hại theo liều

Cấu hình phẳng, nguồn BM25, dev n=81, hit@8 mức Technique cha:

| | hit@8 cha | giây | McNemar so với không rerank |
| --- | --- | ---: | --- |
| **không rerank** | **56,8%** | 0,4 | — |
| rerank top-20 | 46,9% | 24,1 | hơn 5 / kém 13, p = 0,0963 |
| rerank top-50 | 35,8% | 20,6 | hơn 7 / kém 24, **p = 0,0033** |
| rerank top-100 | 23,5% | 39,2 | hơn 6 / kém 33, **p = 0,0000** |

Thuyết phục nhất không phải từng con số mà là **quan hệ liều lượng**: càng cho
Cross-encoder xếp lại nhiều ứng viên, kết quả càng tệ, đơn điệu. Đó không phải
nhiễu — mô hình đang xếp sai một cách có hệ thống. Nó cũng đắt: 20–39 giây cho
81 cửa sổ, so với 0,4 giây khi tắt.

Cách giải thích cụ thể: `ms-marco-TinyBERT-L-2-v2` là mô hình 2 lớp huấn luyện
trên truy vấn tìm kiếm web ngắn, và nền BERT nên chỉ đọc được 512 token. Văn bản
truy vấn của ta dài ~2.200 ký tự, nên phần nó *thực sự* nhìn thấy là khúc đầu —
dòng tiêu đề khuôn mẫu và một hai sự kiện đầu, tức phần ít thông tin nhất.

### Kết luận chung về khâu truy xuất: BM25 trần trụi thắng mọi thứ đã thử

Ba câu hỏi mà bốn cấu hình được dựng ra để trả lời, nay đều có đáp án, và **cả
ba đều âm**:

| câu hỏi | đáp án | bằng chứng |
| --- | --- | --- |
| Nhúng vector có ích không? | Không. Thua BM25 | 56,8% so với 22–27%, p = 0,00004; trộn RRF cũng không nâng |
| Bộ lọc Tactic có ích không? | Không, ở mọi mức | hit@8 đơn điệu tới n=15, mà n=15 là không lọc |
| Cross-encoder có ích không? | Không, làm hại | 56,8% → 35,8% ở top-50, p = 0,0033, hại theo liều |

**Cấu hình tốt nhất tìm được là đơn giản nhất: BM25 trần trụi trên kho ATT&CK
dựng tử tế.** 56,8% hit@8 ở mức Technique cha, 23,5% ở mã đầy đủ, 0,4 giây cho
81 cửa sổ.

Phải nói rõ phạm vi của kết luận này, nếu không là nói quá. Nó đúng cho: bộ
EVTX, tập dev n=81, một mô hình nhúng (nomic-embed-text), một Cross-encoder
(ms-marco-TinyBERT-L-2-v2), ở mức Technique cha. Nó **không** nói "RAG không
hiệu quả" nói chung. Nó nói rằng trên bài toán này, với những thành phần này,
mỗi lớp phức tạp thêm vào đều làm xấu đi chứ không tốt lên — và đó là một kết
quả đáng báo cáo, vì phần lớn tài liệu về RAG không báo cáo trường hợp như vậy.

### Một giả thuyết còn để ngỏ

Nếu đưa cho Cross-encoder một truy vấn **gọn** (bản V4: chỉ EventID và các trường
dữ liệu, ngắn hơn 43%) thì 512 token của nó sẽ chứa phần nhiều thông tin thay vì
dòng tiêu đề. Đã dựng sẵn:

    python -c "from src.measure import retrieval as r; r.thu_rerank(truy_van_gon=True)"

Nếu vẫn hại thì kết luận mạnh hơn: không phải lỗi cắt cụt. Nếu hết hại thì phải
sửa lại câu kết luận cho đúng. Đây là việc tùy chọn, không chặn gì.

## 11/11/2026 — sửa lại kết luận về Cross-encoder: cắt cụt là một phần nguyên nhân

Chạy lại với truy vấn gọn (bản V4, ngắn hơn 43%, để 512 token của Cross-encoder
chứa dữ liệu sự kiện thay vì dòng tiêu đề khuôn mẫu):

| độ sâu | truy vấn đầy đủ | **truy vấn gọn** | p (gọn, so với không rerank) |
| --- | --- | --- | --- |
| không rerank | 56,8% | 56,8% | — |
| top-20 | 46,9% | **50,6%** | 0,3593 *(trước: 0,0963)* |
| top-50 | 35,8% | **45,7%** | 0,1360 *(trước: 0,0033)* |
| top-100 | 23,5% | **29,6%** | 0,0003 *(trước: 0,0000)* |

**Giả thuyết cắt cụt đúng một phần.** Truy vấn gọn kéo lại được 10 điểm ở top-50
và làm mức hại mất ý nghĩa thống kê ở top-20 và top-50.

Nhưng kết luận chính không đổi: **Cross-encoder vẫn không bao giờ vượt được
không-rerank.** Cao nhất là 50,6% ở top-20, so với 56,8% khi tắt hẳn.

Phải sửa lại cách phát biểu, vì bản viết lúc trước nói quá:

- Sai: "Cross-encoder làm hại, 56,8% → 35,8%, p = 0,0033."
- Đúng: "Cross-encoder không mang lại lợi ích ở bất kỳ độ sâu nào. Mức hại lớn
  đo được lúc đầu phần lớn là lỗi của tôi — đưa cho nó truy vấn 2.200 ký tự mà
  nó chỉ đọc được 512 token. Với truy vấn gọn, nó gần như trung tính ở độ sâu
  nông (p = 0,36 và 0,14) và chỉ còn hại rõ khi xếp lại 100 ứng viên."

### Phép thử cuối cho câu hỏi này

`ms-marco-TinyBERT-L-2-v2` chỉ có **2 lớp** — chọn ở giữa kỳ vì nhanh. Nếu một
mô hình mạnh hơn cũng không ăn thua thì kết luận mới chắc. Đã cho phép chọn mô
hình:

    python -c "from src.measure import retrieval as r; r.thu_rerank(truy_van_gon=True, cac_do_sau=(20,50), ten_rerank='cross-encoder/ms-marco-MiniLM-L-6-v2')"

MiniLM-L-6 có 6 lớp, vẫn nhanh, tải khoảng 90 MB lần đầu. Đây là phép thử cuối
cho câu hỏi Cross-encoder: trần còn bỏ ngỏ là 84%, nên đáng một lần thử nữa
trước khi chốt.

## 11/11/2026 — đáp án cuối cho Cross-encoder, và khâu sinh đã nối xong

### Mô hình mạnh hơn: trung tính, với giá 300 lần thời gian

`ms-marco-MiniLM-L-6-v2` (6 lớp) thay cho TinyBERT-L-2 (2 lớp), truy vấn gọn,
dev n=81, hit@8 mức Technique cha:

| | TinyBERT-L-2 | **MiniLM-L-6** | giây (MiniLM) |
| --- | --- | --- | ---: |
| không rerank | 56,8% | 56,8% | 0,4 |
| rerank top-20 | 50,6% | **54,3%** | 124,7 |
| rerank top-50 | 45,7% | 44,4% | 166,5 |

McNemar với không-rerank: top-20 p = 0,7905 (hơn 6 / kém 8), top-50 p = 0,0755.

**Đáp án cuối: Cross-encoder không cải thiện được gì.** Ở trường hợp tốt nhất
tìm được — mô hình 6 lớp, truy vấn gọn, xếp lại 20 ứng viên — nó *trung tính*
(54,3% so với 56,8%, p = 0,79) và tốn **124,7 giây so với 0,4 giây**, tức hơn
300 lần. Hai mô hình, hai cách dựng truy vấn, ba độ sâu: không cấu hình nào
vượt được việc không xếp lại.

Trần 84% (24/37 cửa sổ trượt có nhãn đúng ở hạng 9–31) vẫn bỏ ngỏ. Biết là có
chỗ để cải thiện nhưng hai bộ xếp hạng lại thử qua đều không lấy được — đó là
một câu đáng viết trong phần hạn chế, kèm gợi ý hướng tiếp: bộ xếp hạng lại
huấn luyện riêng cho miền log, hoặc đặc trưng Event ID thay vì văn bản thuần.

### Khâu sinh đã nối xong

- `src/generate/llm.py` — gọi Ollama `/api/chat`, `temperature=0`, `num_ctx` theo cấu hình.
- `src/generate/prompt.py` — prompt có bằng chứng. Viết bằng tiếng Anh có chủ
  đích: kho ATT&CK, tên Technique và tên trường log đều tiếng Anh, hỏi tiếng Anh
  bớt một bước dịch. Đây là chi tiết bên trong, không liên quan ngôn ngữ báo cáo.
- `src/generate/ground.py` — `enforce_grounding`: tách JSON kể cả khi mô hình bọc
  thêm lời dẫn, rồi **loại mọi mã không nằm trong danh sách ứng viên**.
- `src/run.py` — vòng chạy đầu-cuối, ghi file kết quả đúng schema mục 6.6.

Đo thử một prompt thật: 8.270 ký tự, khoảng 2.070 token, thoải mái trong
`num_ctx` 8192.

`tests/test_grounding.py`, 8/8 xanh. Test quan trọng nhất là
`test_loai_ma_ngoai_danh_sach`: mã **đúng** nhưng không có trong ứng viên vẫn
phải bị loại, vì nó đến từ trí nhớ của mô hình chứ không từ bằng chứng. Không có
ràng buộc đó thì phép so A với B′ không trả lời được câu "RAG có ích không".

Một phân biệt khác đã có test: `pred: []` (mô hình nói không có ứng viên nào hợp)
**khác** `pred: null` kèm `error` (không đọc được câu trả lời). Hai thứ phải đếm
riêng — đúng lý do giữa kỳ phải giải thích mẫu số 44 thay vì 50.

## 12/11/2026 — Ollama chạy 100% CPU; rút xuống hai cấu hình

### Chẩn đoán

`/api/ps` sau một lượt chat: `qwen2.5:7b: 0% GPU (0,0 GB trên GPU / 5,5 GB tổng)`.
Toàn bộ suy luận trên CPU. Đây là ràng buộc cứng, không phải chi tiết kỹ thuật.

Lệnh `python -m src.generate.llm` nay in dòng này ngay sau bước 2. Bản đầu tôi
đặt phép kiểm ở đầu hàm nên nó luôn báo "chưa có mô hình nào" — Ollama dỡ mô
hình khỏi bộ nhớ sau vài phút rỗi, nên phải hỏi **sau** một lượt gọi.

### Cắt prompt: ăn thua

| | trước | sau |
| --- | --- | --- |
| trễ trung vị | 111,9s | **63,9s** |
| trễ trung bình | 139,5s | 83,0s |
| prompt trung bình | ~2.674 token | ~1.435 token |

Giảm 43%. Làm được vì bản log gọn cho độ chính xác truy xuất y hệt bản đầy đủ,
nên khâu truy xuất vẫn đọc bản đầy đủ còn prompt dùng bản gọn, cộng với rút mô
tả ứng viên từ 700 xuống 300 ký tự.

### Hai thứ tôi sửa sai trước đó, ghi lại để không lặp

1. `num_predict=300` **không đủ** chứa câu trả lời, nên JSON bị cắt giữa chừng và
   thành không hợp lệ. Cách sửa của tôi đẻ ra kiểu hỏng mới, và vì mô hình vẫn
   sinh đủ 300 token nên trễ còn tăng. Cách đúng là **ép lược đồ** để câu trả
   lời ngắn từ đầu, không phải cắt ngang nó.
2. Lược đồ bản đầu không chặn độ dài `evidence`, nên mô hình chép cả đoạn mô tả
   Technique vào đó rồi lại bị cắt. Nay `maxItems: 1, maxLength: 120`.

### Ngân sách và quyết định

Ở 83 giây mỗi cửa sổ: một lượt dev 1,9 giờ, một lượt test 4,3 giờ, **kế hoạch cũ
12 lượt là 51 giờ** — không khả thi.

**Quyết định: giữ `qwen2.5:7b`, bỏ xuống hai cấu hình A và B′, giữ nguyên tập
test 185 và giữ nguyên 3 lần lặp.** Sáu lượt, khoảng 26 giờ, chia bốn năm đêm.

Bỏ C′ và C0 là có căn cứ chứ không phải cắt cho đủ giờ: hai câu hỏi chúng trả
lời đã có đáp án dứt khoát ở mục 5.7 và 5.9, với phép đo còn sạch hơn vì tách
biệt được khỏi khâu sinh. Giữ 7b thay vì hạ xuống 3b vì đổi mô hình là đổi đối
tượng nghiên cứu và mất tính so sánh với báo cáo giữa kỳ.

### `configs/B.yaml` đã tắt rerank

Ba lý do độc lập: không vượt được không-rerank (p = 0,79), tốn hơn 300 lần thời
gian, và giữ một mô hình PyTorch trong bộ nhớ tranh chỗ với LLM — đã gây lỗi
HTTP 500 khi Ollama nạp `qwen2.5:7b`. Lý do ghi thẳng trong file cấu hình.

### Đường chạy cấu hình A đã kiểm

Chưa chạy thật lần nào nên tôi kiểm bằng LLM giả: A dựng prompt 1.320 ký tự
không có mục CANDIDATES và hỏi từ trí nhớ mô hình; C0 dựng 4.394 ký tự có 8 ứng
viên. Cùng một câu trả lời giả `T1078`: A giữ lại, C0 **loại bỏ** vì nó không
nằm trong danh sách ứng viên. Grounding làm đúng việc.

Các tệp `results/*s99.json` là của phép kiểm này, xoá được.

## 12/11/2026 — kết quả trung tâm: RAG giúp, và giúp rõ rệt

Hai lượt đầy đủ trên tập dev (n=81), cùng thứ tự cửa sổ, `qwen2.5:7b`,
`temperature=0`.

| | A (không RAG) | **B′ (BM25 phẳng)** |
| --- | --- | --- |
| micro, mức Technique cha | 2,5% (0,7–8,6) | **22,2%** (14,5–32,4) |
| macro, mức Technique cha | 3,3% | **18,5%** |
| micro, mã đầy đủ | 1,2% | 7,4% |
| macro, mã đầy đủ | 0,3% | 6,6% |
| mã không dùng được | **6,2%** | **0,0%** |
| đoán phổ biến nhất | T1059, 82,7% số cửa sổ | T1685.001, 12,3% |
| trễ trung vị | 23s | 48s |
| lượt lỗi | 0 | 0 |

**McNemar chính xác theo cặp, mức cha: B′ hơn ở 18 cửa sổ, kém ở 2, p = 0,000402.**

### Ba cách RAG giúp, đo riêng được

1. **Độ chính xác**: 2,5% lên 22,2% micro, gấp gần chín lần.
2. **Hết sụp về một câu trả lời.** Không có bằng chứng, mô hình đoán T1059 cho
   82,7% số cửa sổ — nó không suy luận mà chọn mặc định. Có ứng viên thì đoán
   phổ biến nhất chỉ còn 12,3%.
3. **Hết mã không tồn tại.** A sinh ra `T1250` (không có trong ATT&CK 20.1),
   `T1562.002` và `T1215` (đã revoked) — 6,2% số dự đoán. B′ bằng 0 **theo thiết
   kế**, vì mọi mã đều phải nằm trong 8 ứng viên lấy từ STIX. Lợi ích này độc
   lập với độ chính xác và có lẽ quan trọng hơn trong thực tế: một mã không tồn
   tại thì phân tích viên không tra cứu được.

### Tách lỗi truy xuất khỏi lỗi sinh

| | số cửa sổ | mô hình chọn đúng |
| --- | ---: | --- |
| nhãn đúng **có** trong 8 ứng viên | 43 | 41,9% (28,4–56,7) |
| nhãn đúng **không** có trong ứng viên | 38 | 0 — grounding chặn lại, đúng thiết kế |

Trần do khâu truy xuất đặt ra là 53,1%; hệ thống đạt 22,2%; tức chuyển đổi được
**42% số cơ hội** mà truy xuất tạo ra. Mất mát chia gần đều hai nửa: 46,9% mất ở
truy xuất, 30,9% mất ở khâu sinh. Cả hai đều là chỗ đáng cải thiện, không bên
nào áp đảo.

Mười lượt trả về danh sách rỗng. Sáu trong số đó là **đúng** — nhãn đúng thật sự
không có trong ứng viên, mô hình nói "không cái nào hợp" thay vì đoán bừa. Bốn
lượt còn lại là bỏ lỡ.

### Đối chiếu ngưỡng — chưa đạt, và phải nói thẳng

- mốc tầm thường mạnh nhất B4: **15,3%** macro
- B′ trên dev: **18,5%** macro
- ngưỡng đạt trên tập test: **25,3%** macro

B′ vượt mốc tầm thường nhưng **chưa tới ngưỡng đạt**, và chưa vượt 10 điểm như
tiêu chí yêu cầu. Đây là số trên dev, một lượt chạy; tập test sẽ cho con số
chính thức. Không được dùng con số dev để tuyên bố đạt hay không đạt.

### Cổng 1: ĐẠT

Tiêu chí: pipeline chạy đầu-cuối trên tập dev, và hai test ở mục 6.7 đều xanh.
Cả hai đã thoả — thực tế là 23 test xanh, và hai lượt dev đầy đủ không lỗi lượt
nào. Cổng 2 (mở tập test) là bước tiếp theo, và không lùi lại được.

## 12/11/2026 — chốt cấu hình và MỞ CỔNG 2

### B20 so với B′ trên dev, và quyết định

| | B′ (8 ứng viên) | **B20 (20 ứng viên)** |
| --- | --- | --- |
| micro, mức cha | 22,2% | **28,4%** |
| macro, mức cha | 18,5% | **20,3%** |
| trần do truy xuất | 53,1% | **67,9%** |
| **tỉ lệ chuyển đổi** | **41,9%** | **41,8%** |
| trả về rỗng | 10 | 1 |
| trễ trung vị | 48s | 63s |

McNemar: B20 hơn ở 7 cửa sổ, kém ở 2, **p = 0,1797 — chưa có ý nghĩa thống kê**.

Chọn B20 vì **cơ chế**, không vì điểm số: tỉ lệ chuyển đổi gần như không đổi
(41,9% so với 41,8%), nghĩa là nỗi lo "nhiều ứng viên thì mô hình lẫn hơn" không
xảy ra, và độ chính xác bám sát trần của khâu truy xuất. Nâng trần là nâng kết
quả. Báo cáo phải ghi đúng như vậy, kèm con số p chưa đạt.

Đã dựng `configs/B50.yaml` nhưng **không dùng**: 171 giây mỗi cửa sổ, ba lượt
trên test là 26 giờ, vượt ngân sách đã chốt, và prompt 5.221 token sát `num_ctx`.

### Cổng 2 đã mở

`labels/GATE2_DA_MO.txt`, ngày 12/11/2026. Ba điều kiện đã kiểm: Cổng 1 đạt,
siêu tham số đã khoá (`labels/cau_hinh_da_khoa.md`), sha256 tập test khớp
`187ffbdf…` với 185 cửa sổ.

`labels/cau_hinh_da_khoa.md` khai báo **đầy đủ những gì đã dò trên dev**, để
người đọc tự đánh giá rủi ro khớp quá. Điểm đáng nói: phần lớn phép dò nằm ở
khâu truy xuất và không gọi LLM, nên không đụng tới cách mô hình trả lời. Chỉ
có `top_techniques` được chọn bằng kết quả đầu-cuối.

### Về `--seed`

Cờ này **chỉ để đặt tên lượt chạy**, cố ý không truyền xuống Ollama. Ba lần lặp
tồn tại để đo dao động tự thân của mô hình; truyền seed xuống là ép ba lượt ra
kết quả y hệt và con số "độ ổn định" thành vô nghĩa. Ở giữa kỳ, cùng một cấu
hình chạy hai lần đã lệch 26 trong 50 cửa sổ dù `temperature = 0`.
