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

## 12/11/2026 — phiếu gán nhãn cho phép đo kappa

`python -m src.tao_phieu_kappa --luot 1` → `labels/kappa_luot1.csv`, 50 cửa sổ,
kèm văn bản từng cửa sổ ở `labels/kappa_cua_so/`.

**Một quyết định phương pháp.** Mục 3.1 mô tả Tầng 2 là "AI đề xuất, người thẩm
định". Nếu cái AI đó chính là hệ thống đang được đánh giá thì nhãn vàng bị
nhiễm — nó nghiêng về đúng những gì hệ thống sinh ra, và không sửa được ở khâu
phân tích. Nên **mẫu kappa gộp luôn với tập chứng thực không-AI của Tầng 3**:
gán thủ công hoàn toàn, không đề xuất nào từ hệ thống. Phục vụ cả hai mục đích
và ít việc hơn làm riêng.

Người gán nhãn **được** thấy văn bản cửa sổ đã lọc và nhãn Tầng 1 từ tên thư
mục (sự thật có sẵn, không phải đề xuất của máy). **Không** thấy đường dẫn hay
tên tệp — đã kiểm 0/50 tệp có rò rỉ mã ATT&CK, chú thích RuleName của Sysmon
cũng đã bị che.

Hạt giống chọn mẫu `20261112`, cố định ở cả hai lượt. Thứ tự xáo bằng hạt giống
101 (lượt 1) và 202 (lượt 2), để lượt 2 không nhớ theo vị trí.

`labels/kappa_huong_dan.md` ghi tiêu chí. Đây là tài liệu quan trọng nhất của
phép đo: kappa không đo gán đúng hay sai, nó đo tiêu chí có đủ rõ để lặp lại
sau sáu tuần hay không. Không sửa nó giữa hai lượt.

## 13/11/2026 — KẾT QUẢ CHÍNH THỨC TRÊN TẬP TEST

Sáu lượt, 185 cửa sổ, 0 lỗi. Mức Technique cha là số chính.

| | micro | macro |
| --- | --- | --- |
| A — không RAG | 2,16% [2,16–2,16] | 2,15% [2,15–2,15] |
| **B′-20 — BM25, 20 ứng viên** | **29,19%** [29,19–29,19] | **18,25%** [18,25–18,25] |

Mã đầy đủ: A 1,08% / 0,15%; B′-20 14,59% / 10,80%.

**McNemar chính xác theo cặp, cả ba seed giống nhau: B′-20 hơn ở 54 cửa sổ, kém
ở 4, p = 3,17 × 10⁻¹².** RAG giúp, không còn gì phải bàn.

### Ngưỡng đạt: KHÔNG ĐẠT

- ngưỡng đã đăng ký trước: **25,3% macro**
- B′-20 đạt: **18,25% macro**

Không đạt. Ngưỡng này được chốt ngày 11/11 **trước khi** mở tập test, ghi trong
`labels/cau_hinh_da_khoa.md` và đã commit. Không nới.

### So với mốc tầm thường, tính lại riêng trên 185 cửa sổ test

| | micro | macro |
| --- | --- | --- |
| B4 (EventID + Provider), 1-NN | 20,54% | 9,26% |
| B′-20 | 29,19% | 18,25% |

McNemar theo cặp trên micro: hệ thống hơn ở 42 cửa sổ, kém ở 26, **p = 0,0681 —
chưa đạt p < 0,05**. Macro thì gần gấp đôi (18,25% so với 9,26%) nhưng macro
không phải thống kê theo từng cửa sổ nên không có phép so theo cặp tương ứng.

Lưu ý: B4 đo trên cả 266 cửa sổ cho 15,3% macro, còn tính riêng trong 185 cửa sổ
test cho 9,26% — vì 1-NN leave-one-out trong một tập nhỏ hơn thì ít hàng xóm hơn.
Ngưỡng 25,3% lấy theo con số 15,3% đã đăng ký trước, nên giữ nguyên; con số
9,26% là tính thêm sau, ghi để tham khảo chứ không dùng để đổi ngưỡng.

### Phân rã lỗi

| | tỉ lệ |
| --- | ---: |
| trần do khâu truy xuất (nhãn đúng nằm trong 20 ứng viên) | 62,2% (115/185) |
| trong đó mô hình chọn đúng | 47,0% (38,1–56,0) |
| **hệ thống đạt** | **29,2%** (23,1–36,1) |
| mất ở khâu truy xuất | 37,8% |
| mất ở khâu sinh | 33,0% |

Mất mát chia gần đều hai nửa. Không bên nào áp đảo, nên cả hai đều là hướng cải
thiện chính đáng cho người làm tiếp.

### Ba lợi ích khác của RAG, đo riêng được

| | A | B′-20 |
| --- | --- | --- |
| mã ATT&CK không dùng được | **3,2%** | **0,0%** |
| đoán phổ biến nhất chiếm | T1059, **81,8%** số cửa sổ | T1685.001, 20,5% |
| trả về rỗng (nói "không biết") | 0 | 5 cửa sổ, 2 trong đó là đúng |
| trễ trung vị | 23s | 68s |

### Độ dao động giữa ba lượt — gần như không có

| | giống hệt cả ba lần | khác theo cặp |
| --- | --- | --- |
| A | 183/185 (98,9%) | 1, 2, 1 cửa sổ |
| B′-20 | 184/185 (99,5%) | 1, 1, 0 cửa sổ |

micro và macro trùng tới hai chữ số thập phân ở cả ba lượt, biên độ 0,00 điểm.

Giữa kỳ, cùng một cấu hình chạy hai lần lệch 26 trong 50 cửa sổ. Giải thích hợp
lý nhất: lược đồ JSON đã bó chặt không gian đầu ra. Đây là **giải thích, chưa
phải kết luận** — giữa kỳ khác cả bài toán lẫn pipeline.

Ba lần lặp vì vậy không thừa: chính nhờ chạy ba lần mới biết nó ổn định, và đó
là một kết quả.

## 13/11/2026 — Lỗi ở khâu sinh: mô hình không hề đọc được phần phân biệt

Phân rã kết quả chính thức cho thấy 61 trong 185 cửa sổ test có nhãn đúng **nằm
trong** danh sách 20 ứng viên mà mô hình vẫn chọn sai. Đi kiểm tra prompt thực
tế thì phát hiện nguyên nhân không nằm ở năng lực mô hình.

`prompt.py` cắt mỗi dòng ứng viên theo `DAI_UNG_VIEN_GON = 300` ký tự
(`run.py` gọi `gon=True`). Phần `Phat hien:` của đoạn tri thức — phần duy nhất
chứa Event ID, tên kênh log và tên trường — bắt đầu ở vị trí trung vị **1393**
ký tự. Hệ quả đo được:

| mức cắt | số đoạn mất hẳn phần `Phat hien` |
| ---: | ---: |
| 300 ký tự (mức dùng thật) | **706/706 (100,0%)** |
| 700 ký tự | 662/706 (93,8%) |

Tức là khâu truy xuất đối chiếu log với văn bản có từ vựng log, nhưng cái đưa
vào prompt thì đã cắt mất đúng phần đó cho **toàn bộ** ứng viên.

Phần 300 ký tự còn lại tiêu gần hết vào ba thứ không phân biệt được: mã và tên
Technique (đã có ở dòng đầu của chính dòng ứng viên), Tactic (cũng đã có ở dòng
đầu), và danh sách nền tảng (gần như giống nhau giữa các Technique). Ví dụ cặp
T1098 Account Manipulation và T1136 Create Account — cặp bị lẫn trong 3 cửa sổ
sai `evtx-0021/0023/0025` — mô hình chỉ đọc được khoảng 95 ký tự văn xuôi khái
quát về mỗi bên, không có một tên trường log nào:

> T1098 — "Adversaries may manipulate accounts to maintain and/or elevate access
> to victim systems…"
> T1136 — "Adversaries may create an account to maintain access to victim
> systems…"

Sau khi đổi sang lấy từ phần `Phat hien`, cùng hạn mức 300 ký tự:

> T1098 — "Nguồn log: WinEventLog:Security EventCode=4738, 4728, 4670;
> WinEventLog:Sysmon EventCode=1…"
> T1136 — "Nguồn log: WinEventLog:Security EventCode=4720;
> WinEventLog:Sysmon EventCode=1…"

4738/4728/4670 là sửa tài khoản, thêm thành viên nhóm, đổi quyền; 4720 là tạo
tài khoản. Đây đúng là tín hiệu phân biệt hai Technique.

Độ dài prompt **không đổi** (8623 ký tự ở `evtx-0021` cho cả hai kiểu), nên độ
trễ không đổi. Đây là đánh đổi nội dung, không phải đánh đổi tốc độ.

### Cách cài đặt, và vì sao cài đặt như vậy

Thay vì sửa thẳng, thêm một khoá cấu hình `prompt.ung_vien_van_ban`
(`mo_ta` | `phat_hien`), mặc định `mo_ta`. `build.py` nay ghi thêm hai trường
`mo_ta` và `phat_hien` cạnh `van_ban`. Ba điều đã kiểm chứng bằng mã:

1. `van_ban` — thứ khâu truy xuất đối chiếu — **không khác một byte** nào trên
   cả 706 Technique, nên mọi số liệu truy xuất ở mục 5.x vẫn tái lập.
2. Prompt trên đường mặc định `mo_ta` **giống hệt từng byte** so với mã cũ.
3. `config_hash` của `B20.yaml` vẫn là `7eec02fc4d10`, khớp cả ba file kết quả
   test chính thức.

Nghĩa là kết quả đã báo cáo không bị ảnh hưởng, và cấu hình mới `B20PH.yaml`
chỉ khác `B20.yaml` **đúng một khoá**.

### Ghi chú phương pháp — cấu hình này là hậu nghiệm

`B20PH` được nghĩ ra **sau** khi đã mở Cổng 2 và đã xem phân rã kết quả test
của `B20`. Nó vì vậy **không phải cấu hình tiền đăng ký**. Quy tắc tự áp:

- chỉ đo trên tập dev 81 cửa sổ;
- nếu thắng trên dev thì chạy **đúng một lần** trên test, báo cáo **cạnh**
  `B′-20` chứ không thay thế, và ghi rõ trong báo cáo rằng nó là hậu nghiệm;
- `B′-20` vẫn là hệ thống được báo cáo chính thức với ngưỡng đã đăng ký.

### Mốc dev phải vượt (B20, `20261112-B20-evtx-dev-s1`)

| | giá trị |
| --- | ---: |
| micro mức cha | 28,4% (19,7–39,0) |
| macro mức cha | 20,3% |
| trần truy xuất | 67,9% (55/81) |
| tỉ lệ chuyển đổi | 41,8% |
| nhãn vàng có trong ứng viên mà chọn sai | **32 cửa sổ** |
| trễ trung vị | 63s |

Khâu truy xuất không bị sửa nên trần 67,9% giữ nguyên; mọi cải thiện phải đến
từ tỉ lệ chuyển đổi trên 32 cửa sổ đó. Dự đoán trước khi chạy, ghi lại để
không tự chỉnh về sau: nếu cơ chế đúng thì micro tăng; nếu phần `Phat hien`
của ATT&CK quá khái quát ở nhiều Technique thì có thể không tăng, và đó cũng là
một kết quả phải báo cáo.

### Đo khả năng thành công TRƯỚC khi chạy, và một tự sửa

Trước khi tiêu 1,5 giờ cho một lượt chạy, đo thẳng xem cơ chế có cửa hay không,
không cần gọi LLM: trên 32 cửa sổ dev thuộc nhóm "lỗi khâu sinh", lấy Event ID
mà phần `Phat hien` của mỗi ứng viên nêu ra, đối chiếu với Event ID thật trong
log, rồi xem nhãn vàng có nổi lên không.

| | số cửa sổ |
| --- | ---: |
| có tín hiệu Event ID, và tín hiệu **phân biệt được** giữa các ứng viên | 22/32 (69%) |
| nhãn vàng có Event ID trùng log | 12/32 (38%) |
| nhãn vàng lên hạng 1 nếu xếp theo Event ID | 6/32 (19%) |
| nhãn vàng lên hạng ≤ 3 | 12/32 (38%) |

Mặt rủi ro, đo trên 23 cửa sổ hiện **đang đúng**:

| | số cửa sổ |
| --- | ---: |
| nhãn vàng vẫn có Event ID trùng log, ≥ mọi đối thủ | 10/23 (an toàn) |
| nhãn vàng không trùng, hoặc có ứng viên **sai** trùng mạnh hơn | 13/23 (có thể lật) |

Năm cửa sổ trong nhóm rủi ro có một ứng viên sai trùng Event ID mạnh hơn hẳn
nhãn vàng: `evtx-0078` (0 so với 1), `evtx-0102` (1 so với 2), `evtx-0114`
(0 so với 1), `evtx-0151` (0 so với 2), `evtx-0189` (0 so với 3).

**Kết luận từ hai bảng trên: phương án `B20PH` — chỉ lấy phần `Phat hien`, giữ
nguyên 300 ký tự — bị loại.** Nó đánh cược: được 12 cửa sổ, nhưng đặt 13 cửa sổ
đang đúng vào chỗ mất thông tin. Tổng không đoán được.

Đồng thời phải tự sửa một chỗ đã viết sai ở trên: phần tiền tố thừa có **trung
vị 95 ký tự**, không phải ~200. T1098 với 10 nền tảng là một trong 5/706 trường
hợp tệ nhất, và kết luận "300 ký tự chỉ còn ~95 ký tự nội dung" là suy rộng từ
một ví dụ. Số đúng: nội dung `Mo ta` mô hình đọc được có trung vị **205** ký tự.

### Phương án được chọn: `B20CH` — giữ cả hai, nâng hạn mức

Hai phép đo nữa cho thấy không cần phải chọn giữa `Mo ta` và `Phat hien`:

1. Mức cắt 300 **chưa từng được đo**. Docstring của `prompt.dung()` ghi đúng câu
   "chua biet no anh huong the nao nen phai do, khong doan". Nó là mặc định, không
   phải kết luận.
2. Prompt hiện chỉ dùng ~2.155 trong 8.192 token — còn thừa khoảng 6.000 token.

Nên `B20CH` bỏ phần tiền tố trùng lặp, nâng hạn mức lên 550 ký tự, rồi chia cho
cả hai phần theo tỉ lệ 45/55, bên nào ngắn thì nhường phần dư cho bên kia.

| kiểu | độ dài prompt `evtx-0021` | xấu nhất (log đầy 6.000 ký tự) |
| --- | ---: | ---: |
| `mo_ta` (B20 hiện tại) | 2.155 token | — |
| `ca_hai` 550 (B20CH) | 3.500 token | 4.780 token / num_ctx 8.192 |

Không cửa sổ nào mất thông tin so với B20, và mọi cửa sổ đều được thêm phần
`Phat hien`. Giá phải trả là độ trễ: prompt dài hơn 62%, mà trên CPU thì khâu
nạp prompt chiếm phần lớn thời gian, nên trễ trung vị dự kiến tăng từ 63s lên
khoảng 85–95s, tức lượt chạy dev khoảng 2 giờ thay vì 1,5 giờ.

`B20CH` đổi **ba** thứ cùng lúc so với B20: bỏ tiền tố, nâng hạn mức, thêm phần
`Phat hien`. Nếu nó thắng thì **không** kết luận được thứ nào gây ra, và báo cáo
phải ghi đúng như vậy. `configs/B20PH.yaml` giữ lại để tách riêng nếu còn thời
gian — nhưng đó là lượt chạy thứ ba, chỉ làm khi báo cáo đã xong.

### Dự kiến, ghi trước để sau không tự chỉnh

Tín hiệu Event ID có ở 12/32 cửa sổ sai. Phép đo này chỉ đếm Event ID, trong khi
phần `Phat hien` còn chứa tên tiến trình, đường dẫn tệp và mẫu câu lệnh
(`usermod`, `/etc/passwd`, `dscl . -create`), nên 12/32 là **giới hạn dưới** của
tín hiệu, còn 13/23 là **giới hạn trên** của rủi ro. Bất đối xứng này nghiêng về
phía tăng.

Nếu mô hình chuyển hoá được một nửa trong 12 cửa sổ đó thì dev micro tăng khoảng
7 điểm, từ 28,4% lên khoảng 36%. Nhưng ngưỡng của đề tài là **25,3% macro trên
test**, mà B′-20 đang ở 18,25% macro; micro tăng không chuyển một đổi một sang
macro. Nên phép sửa này **có thể thu hẹp khoảng cách nhưng khó vượt ngưỡng**, và
điều đó không phải lý do để bỏ nó — chỉ là lý do để không hứa trước.

### Sự cố vận hành 13/11/2026 — thử máy 2 cửa sổ chặn mất lượt chạy đầy đủ

`schema.ghi()` cố tình từ chối ghi đè (`FileExistsError`, "khong ghi de ket qua
cu") — đúng về mặt an toàn dữ liệu. Nhưng `run_id` chỉ gồm ngày, tên cấu hình,
bộ dữ liệu, split và seed, nên lượt **thử máy** `--limit 2` và lượt **đầy đủ**
81 cửa sổ trong cùng một ngày sinh ra y hệt một `run_id`.

Hệ quả: lượt đầy đủ chạy trọn 2 giờ rồi mới chết ở bước ghi file cuối. Checkpoint
`.dang-chay.json` vẫn còn nên không mất dữ liệu, nhưng mất 2 giờ chờ.

Phát hiện lúc lượt chạy mới bắt đầu vài phút, xử lý bằng cách chuyển hai file thử
máy sang `results/thu-may/` — thư mục con nên không khớp glob `results/*.json`
của các script phân tích.

Bài học ghi lại cho lần sau: **thử máy bằng `--limit` phải đổi seed**, ví dụ
`--seed 99`, để không chiếm tên file của lượt thật. Quy ước `--seed 99` cho thử
máy đã có từ 11/11 (`20261111-A-evtx-dev-s99`, `20261111-C0-evtx-dev-s99`) nhưng
lần này không áp dụng. Đây là lần thứ hai một lượt chạy dài bị mất vì lý do ngoài
mô hình, sau vụ Windows tự cập nhật ngày 12/11.

## 14/11/2026 — Kết quả: `B20CH` KHÔNG cải thiện. Giả thuyết bị bác bỏ trên dev

Lượt chạy `20261113-B20CH-evtx-dev-s1`, 81 cửa sổ, 0 lỗi.

| | B20 | B20CH |
| --- | ---: | ---: |
| micro mức cha | **28,4%** (19,7–39,0) | **23,5%** (15,6–33,8) |
| macro mức cha | 20,3% | 21,1% |
| trần truy xuất | 67,9% (55/81) | 67,9% (55/81) |
| tỉ lệ chuyển đổi | 41,8% | **34,5%** |
| số Technique mỗi lượt | 1,07 | 1,02 |
| đoán phổ biến nhất chiếm | 19,8% | 13,6% |
| trễ trung vị | 63s | **106s** |

McNemar ghép cặp trên 81 cửa sổ: **được 2, mất 6, p = 0,2891** — không có ý
nghĩa thống kê. Phát biểu đúng là: **không có bằng chứng cải thiện**, và cũng
không đủ bằng chứng kết luận nó tệ hơn một cách chắc chắn; dữ liệu không phân
biệt được. Nhưng điểm ước lượng đi xuống, và cái giá độ trễ thì chắc chắn: +68%.

| cửa sổ MẤT | vàng | B20 | B20CH | hạng vàng |
| --- | --- | --- | --- | ---: |
| evtx-0034 | T1098 | T1098 ✓ | T1134.005 | 10 |
| evtx-0062 | T1197 | T1197 ✓ | T1204.002 | 1 |
| evtx-0078 | T1543.003 | T1543 ✓ | T1134.004 | 10 |
| evtx-0145 | T1685 | T1685.001 ✓ | `[]` (rỗng) | — |
| evtx-0157 | T1685.001 | T1685.005 ✓ | T1069.003 | — |
| evtx-0189 | T1003 | T1003.001 + T1059.001 ✓ | T1059.001 | — |

| cửa sổ ĐƯỢC | vàng | B20 | B20CH | hạng vàng |
| --- | --- | --- | --- | ---: |
| evtx-0135 | T1207 | T1685.001 | T1207 ✓ | 1 |
| evtx-0239 | T1135 | T1021.002 | T1135 ✓ | 3 |

### Đã kiểm tra khả năng lỗi đo trước khi nhận là phát hiện

Theo nguyên tắc đã ghi ngày 12/11 — "một kết quả âm bất thường phải bị nghi là
lỗi đo trước khi được nhận là phát hiện" — bốn chỗ đã kiểm:

1. Danh sách ứng viên **khác nhau 0/81 cửa sổ** — khâu truy xuất đúng là không
   bị sửa, và trần 67,9% giữ nguyên tuyệt đối ở cả hai lượt.
2. 0 lỗi, 0 mã ATT&CK không dùng được ở cả hai lượt.
3. Ghép cặp đủ 81 cửa sổ, cùng thứ tự.
4. Có cơ chế giải thích được: **số Technique mỗi lượt giảm 1,07 → 1,02**. Phần
   `Phat hien` làm mô hình quyết đoán hơn, trả lời hẹp hơn — `evtx-0145` còn trả
   về rỗng, `evtx-0189` bỏ mất mã đúng trong hai mã nó từng nêu. Với chỉ số
   micro tính "nhãn vàng có nằm trong tập dự đoán hay không", trả lời hẹp hơn
   thì cơ học là ít trúng hơn.

Kết quả vì vậy nhất quán nội tại, không phải lỗi đo.

### Phép đo trước khi chạy đã dự báo đúng

Dự báo ghi trước: 13/23 cửa sổ đang đúng "có thể lật". Thực tế mất 6, trong đó
**5 nằm trong nhóm đã cảnh báo** (`evtx-0062`, `evtx-0078`, `evtx-0145`,
`evtx-0157`, `evtx-0189`), chỉ `evtx-0034` ngoài dự báo. Mặt tăng thì dự báo
"12/32 cửa sổ có tín hiệu Event ID" chỉ thành 2 cửa sổ thật.

Tức là phép đo rẻ 30 giây bằng đối chiếu Event ID **ước lượng rủi ro khá đúng
nhưng ước lượng lợi ích quá lạc quan**. Bài học cho phần sau: tín hiệu tồn tại
trong văn bản không có nghĩa mô hình 7B dùng được tín hiệu đó.

### Quyết định

- `B′-20` **vẫn là hệ thống được báo cáo chính thức**. Không có gì phải sửa lại.
- `B20CH` **không** được chạy trên tập test. Nó thua trên dev, nên theo đúng quy
  tắc tự áp ngày 13/11 thì nó dừng ở đây.
- `B20PH` (chỉ phần `Phat hien`, hạn mức 300) cũng **không** chạy. Nó là phương
  án hẹp hơn của cùng một giả thuyết vừa bị bác bỏ, và nó còn lấy mất phần
  `Mo ta` của 13 cửa sổ đang đúng.
- Mã của cả ba kiểu (`mo_ta`, `phat_hien`, `ca_hai`) **giữ lại** trong
  `prompt.py`, vì đường mặc định `mo_ta` đã được chứng minh giống hệt từng byte
  nên không có rủi ro, và vì hai cấu hình kia là bằng chứng của phép thử này.

### Phát hiện này nói gì cho báo cáo

Câu hỏi "khâu sinh mất 33% — có sửa được bằng cách cho mô hình đọc phần hướng
dẫn phát hiện không?" nay **đã có câu trả lời bằng số liệu, và câu trả lời là
không**. Đó là câu hỏi thứ tư được trả lời âm, cùng với vector, bộ lọc Tactic và
Cross-encoder.

Điểm đáng nói hơn: phần `Phat hien` của ATT&CK **có** chứa đúng tín hiệu phân
biệt — T1098 ra `EventCode=4738, 4728, 4670`, T1136 ra `EventCode=4720` — nhưng
`qwen2.5:7b` không chuyển được tín hiệu đó thành câu trả lời đúng. Giới hạn vì
vậy không nằm ở kho tri thức mà nằm ở khâu suy luận. Đây là một kết luận cụ thể
hơn hẳn "mô hình nhỏ thì yếu", và nó chỉ ra hướng cho người làm tiếp: mô hình
lớn hơn, hoặc một bước suy luận có cấu trúc, chứ không phải thêm văn bản vào
prompt.

## 15/11/2026 — Phép đo phụ: `qwen2.5:14b`. Nghẽn CÓ một phần ở năng lực mô hình

Lượt `20261114-B20L-evtx-dev-s1`, 81 cửa sổ, 0 lỗi, `num_ctx` 6144. Chỉ khác
`B20` ở tên mô hình và `num_ctx` (đã chứng minh `num_ctx` trung tính: prompt dài
nhất 3.566 token, không cửa sổ nào bị cắt).

| | 7b (B′-20) | 14b (B′-20-14b) |
| --- | ---: | ---: |
| micro mức cha | 28,4% (19,7–39,0) | **34,6%** (25,1–45,4) |
| macro mức cha | 20,3% | **27,1%** |
| micro mức **mã chính xác** | 7,4% (3,4–15,2) | **18,5%** (11,6–28,3) |
| macro mức mã chính xác | 6,4% | **15,0%** |
| trần truy xuất | 67,9% (55/81) | 67,9% (55/81) |
| **tỉ lệ chuyển đổi** | 41,8% | **50,9%** |
| đoán phổ biến nhất chiếm | 19,8% | 8,6% |
| trễ trung vị | 63s | 117s (1,86×) |

### McNemar ghép cặp — hai mức cho hai câu trả lời khác nhau

| mức | 14b được | 14b mất | p |
| --- | ---: | ---: | ---: |
| Technique cha | 10 | 5 | 0,302 — **chưa có ý nghĩa** |
| **mã chính xác** | **9** | **0** | **0,0039 — có ý nghĩa** |

Đây là điểm cốt lõi. Ở mức cha, điểm ước lượng tăng 6,2 điểm nhưng n=81 không đủ
để khẳng định. Ở mức mã chính xác thì **9 cửa sổ được, 0 cửa sổ mất** — không một
cửa sổ nào tệ đi. Đó đúng là năng lực phân biệt sub-technique, tức khâu suy luận
tinh, và nó cải thiện dứt khoát khi tăng kích thước mô hình.

### Nhóm then chốt: 32 cửa sổ có nhãn vàng trong ứng viên mà 7b chọn sai

**14b cứu được 10/32 = 31,2%.** Mẫu điển hình là 14b chọn đúng sub-technique của
đúng Technique cha, chỗ 7b chọn lạc hẳn sang nhánh khác:

| cửa sổ | vàng | 7b | 14b | hạng vàng |
| --- | --- | --- | --- | ---: |
| evtx-0032 | T1098 | T1134.005 | **T1098.007** | 1 |
| evtx-0069 | T1505.001 | T1546.003 | **T1505.001** | 1 |
| evtx-0080 | T1543.003 | T1134.004 | **T1543.003** | 2 |
| evtx-0120 | T1027 | T1134.004 | **T1027.010** | 6 |
| evtx-0163 | T1685.001 | `[]` (rỗng) | **T1685.001** | 2 |
| evtx-0188 | T1003 | T1685.005 | **T1003.003** | 4 |

Năm cửa sổ 14b làm mất ở mức cha, phần lớn do trả lời **hẹp hơn** chứ không phải
sai hẳn: `evtx-0189` 7b nêu hai mã trong đó có mã đúng, 14b chỉ nêu một và bỏ mất
mã đúng; `evtx-0124` 14b trả về rỗng. Chỉ `evtx-0202` (vàng T1110 ở hạng 1, 14b
trả T1003.006) là lỗi suy luận thật.

### Kết luận, và giới hạn của kết luận

Câu "giới hạn nằm ở khâu suy luận, không nằm ở kho tri thức" nay **đã được kiểm
chứng một phần**, với ba mảnh bằng chứng độc lập chỉ cùng một hướng:

1. Trần truy xuất **không đổi tuyệt đối** (67,9%, ứng viên khác nhau 0/81), nên
   mọi thay đổi đều nằm ở khâu sinh.
2. Tỉ lệ chuyển đổi tăng 41,8% → 50,9%.
3. Ở mức mã chính xác: 9 được, 0 mất, p = 0,0039.

Nhưng phải nói rõ phần kết luận KHÔNG đúng: **năng lực mô hình không phải toàn
bộ câu chuyện.** Ngay cả 14b thì tỉ lệ chuyển đổi mới là 50,9% — gần một nửa số
cửa sổ đã truy xuất đúng vẫn bị trả lời sai. Và trần 67,9% thì không mô hình nào
chạm tới được, vì đó là giới hạn của khâu truy xuất.

Giới hạn của chính phép đo này, ghi để không bị hỏi ngược: **một lượt, một seed,
n=81, trên tập dev**, và ở mức cha thì p = 0,302 chưa đạt. Không được phát biểu
"14b tốt hơn ở mức Technique cha" như một kết luận thống kê.

### `B′-20` với 7b vẫn là hệ thống chính thức

Dù 14b có macro dev 27,1%, cao hơn ngưỡng 25,3%, **điều đó không có nghĩa là đã
đạt ngưỡng**. Ngưỡng được đăng ký cho hệ thống đã đăng ký. Đổi mô hình sau khi đã
xem kết quả dev là đúng thứ mà kỷ luật cổng ngăn, và lấy nó làm con số chính sẽ
phá hỏng chính cái xương sống phương pháp của đồ án. Thêm hai lý do thực tế: ba
lượt test với 14b là ~18 giờ, và muốn so RAG công bằng thì phải chạy lại cả cấu
hình A với 14b, thành ~36 giờ.

`B20L` vì vậy ở nguyên vị trí **phép đo phụ cho chương thảo luận**, và chương đó
nay có một khuyến nghị cụ thể cho người làm tiếp thay vì một phỏng đoán: tăng
năng lực mô hình cải thiện khâu sinh một cách đo được, nhưng khâu truy xuất mới
là trần, và đó là chỗ đáng đầu tư trước.

## 19/11/2026 — Trọng số theo trường: âm. Và một lỗi định nghĩa trong chính báo cáo

### Phép thử trọng số: không cải thiện

Giả thuyết: đoạn tri thức hiện là một túi từ phẳng, nên hơn 1.000 ký tự văn xuôi
khái quát của ATT&CK đang pha loãng 400–1.500 ký tự từ vựng log nằm trong phần
`Phat hien`. Thêm nữa, dòng `Nen tang` liệt kê gần như y hệt nhau giữa các
Technique và chứa đúng từ `windows` — một trong bốn từ hút truy vấn đã ghi nhận.

Phép đo không gọi LLM nên chạy hết vài giây. Tám biến thể, tập dev n=81,
`src/measure/trong_so.py`:

| biến thể | hit@8 thô | hit@20 thô | McNemar hit@20 so với G0 |
| --- | ---: | ---: | --- |
| G0 nguyên trạng | 53,1% | 67,9% | — |
| G1 Phát hiện ×2 | 54,3% | **70,4%** | hơn 3 / kém 1, p = 0,6250 |
| G2 Phát hiện ×3 | 53,1% | 67,9% | hơn 3 / kém 3, p = 1,0000 |
| G3 cắt Mô tả còn 400 | 46,9% | 66,7% | hơn 9 / kém 10, p = 1,0000 |
| G4 bỏ hẳn Mô tả | 48,1% | 66,7% | hơn 7 / kém 8, p = 1,0000 |
| G5 bỏ dòng Nền tảng | 48,1% | 69,1% | hơn 3 / kém 2, p = 1,0000 |
| G6 bỏ Nền tảng + PH×2 | 49,4% | 66,7% | hơn 2 / kém 3, p = 1,0000 |
| G7 bỏ Nền tảng, cắt Mô tả, PH×2 | 38,3% | 60,5% | hơn 6 / kém 12, p = 0,2379 |

**Không biến thể nào cải thiện có ý nghĩa.** G1 tốt nhất với +2,5 điểm hit@20,
nhưng hơn 3 kém 1 thì p = 0,625, là nhiễu. Mọi biến thể **bỏ bớt** nội dung đều
làm xấu đi, kể cả bỏ dòng `Nen tang` vốn bị nghi là nhiễu thuần.

Đây là hướng cải thiện thứ năm được đo và là kết quả âm thứ năm, sau nhúng
vector, lọc Tactic, Cross-encoder và nhồi phần phát hiện vào prompt.

### Lỗi định nghĩa: hit@k đang đo một đại lượng mà prompt không nhận

Mốc G0 của phép thử trên ra 53,1% hit@8, trong khi sổ tay và báo cáo ghi 56,8%
cho cùng cấu hình. Theo nguyên tắc đã ghi ngày 12/11, nghi lỗi đo trước, và truy
ra được nguyên nhân thật.

`src/measure/retrieval.py`, hàm `chay_bm25`, **gộp trùng Technique cha trước khi
cắt top-k**:

```
cha = []
for m in thu:
    c = m.split(".")[0]
    if c not in cha: cha.append(c)
hit["cha"][k] += r["technique_parent"] in cha[:k]
```

Nghĩa là "hit@20 ở mức Technique cha" được hiểu là *nhãn đúng nằm trong 20
Technique cha **phân biệt** đầu tiên*, mà để có 20 cha phân biệt thì phải quét
sâu hơn 20 ứng viên rất nhiều. Trong khi đó prompt nhận **20 ứng viên thô**, kể
cả khi nhiều ứng viên cùng một Technique cha.

Đo tách hai yếu tố trên cùng tập dev:

| cách tính hit@k mức Technique cha | k=8 | k=20 |
| --- | ---: | ---: |
| danh sách ứng viên **thô** — thứ prompt thật sự nhận | **53,1%** | **67,9%** |
| danh sách Technique cha **đã gộp trùng** — thứ đang báo cáo | 56,8% | 79,0% |

Hàm truy vấn **không** gây lệch gì: `chuan_hoa` chỉ là vỏ bọc của `doc_su_kien`
cộng `tom_tat`, và hai cách cho số liệu trùng khít. Toàn bộ chênh lệch đến từ
việc gộp trùng.

**Con số 67,9% là đúng.** Nó khớp chính xác trần truy xuất tính độc lập từ file
kết quả chạy thật của B20 trên dev. Còn 79,0% đang đo một đại lượng mà pipeline
không bao giờ gặp.

### Hệ quả, và phần nào KHÔNG bị ảnh hưởng

Không bị ảnh hưởng: mọi **so sánh tương đối** ở khâu truy xuất — vector so với
BM25, quét n_tactics, Cross-encoder, bốn biến thể truy vấn. Tất cả đều đo trên
cùng một cơ sở gộp trùng, nên hướng và mức ý nghĩa của chúng giữ nguyên. Cũng
không ảnh hưởng Chương 4: phép phân rã lỗi ở Mục 4.4 tính từ file kết quả chạy
thật, nên trần 62,2% trên test và 67,9% trên dev vốn đã đúng.

Bị ảnh hưởng: những chỗ gọi hit@k là **trần của khâu sinh**. Phát biểu đó chỉ
đúng với bản thô. Cụ thể trong Chương 3 bản đang viết: Mục 3.8.1 và 3.8.3 ghi
"56,8% hit@8 và 75,3% hit@20" kèm câu "hit@k là trần của khâu sinh" — số đúng
phải là 53,1% và 67,9%.

Đây cũng là một mâu thuẫn nội tại mà hội đồng bắt được: báo cáo nói hit@20 là
79,0% ở Chương 3 nhưng trần truy xuất là 67,9% ở Chương 4. Hai con số đó không
thể cùng đúng nếu không nói rõ chúng đo hai đại lượng khác nhau.

Đã sửa Chương 3 và giữ cả hai định nghĩa, có nhãn rõ ràng cho từng cái.

## 19/11/2026 (tiếp) — Kênh Event ID: kết quả DƯƠNG đầu tiên ở khâu truy xuất

### Vấn đề cần khắc phục

Mục 4.9.2 ghi dạng lỗi truy xuất điển hình: log nói `EventID 4688, 4778, 5142`,
đoạn tri thức nói "Remote Services", không có một từ nào trùng nên BM25 bất lực.
Phép thử trọng số buổi sáng không thể bắc cầu này, vì nó chỉ đổi trọng số **trong
cùng một túi từ**.

Nhưng kho tri thức **có** Event ID: 471 trong 706 Technique có Event ID nằm trong
phần `Phat hien`. Vấn đề là BM25 trộn chúng vào hàng nghìn từ văn xuôi nên tín
hiệu bị chìm. Hướng khắc phục: tách Event ID thành **một kênh đối sánh riêng**,
rồi hợp nhất điểm với BM25. `src/measure/kenh_id.py`.

### Bản đầu: âm, và âm theo liều

Kênh dùng mọi Event ID, đánh trọng số IDF:

| alpha | hit@8 | hit@20 | McNemar hit@20 |
| ---: | ---: | ---: | --- |
| 0 | 53,1% | 67,9% | — |
| 0,25 | 53,1% | 69,1% | hơn 3 / kém 2, p = 1,0000 |
| 0,5 | 50,6% | 63,0% | hơn 4 / kém 8, p = 0,3877 |
| 1,0 | 46,9% | 60,5% | hơn 4 / kém 10, p = 0,1796 |
| 2,0 | 46,9% | 58,0% | hơn 4 / kém 12, p = 0,0768 |

Càng tăng trọng số kênh càng hại, đơn điệu — cùng hình dạng quan hệ liều lượng
đã thấy ở Cross-encoder. Nguyên nhân nhìn ra được từ phân bố: ID Sysmon `1` có
mặt ở 269 Technique, `4688` ở 106. Khớp vào những ID đó thì kênh kéo lên cả một
lớp Technique thực thi tiến trình, đẩy đáp án đúng xuống. IDF mềm không đủ chặn.

### Bản sửa: chỉ giữ Event ID hiếm

Thay IDF mềm bằng ngưỡng cứng — chỉ đối sánh những Event ID có mặt ở không quá
`df` Technique. Kết quả trên dev là một **cao nguyên ổn định**, không phải một
điểm may: không đổi khi alpha chạy 0,3–1,0 và df chạy 10–15, và trong 12 cấu hình
thì 8 cấu hình không mất cửa sổ nào.

| biến thể | hit@8 | hit@20 |
| --- | --- | --- |
| mốc, chỉ BM25 | 53,1% | 67,9% |
| df≤10, alpha=0,30 | **58,0%** (hơn 4 / kém 0, p = 0,125) | **70,4%** (hơn 2 / kém 0, p = 0,500) |

Với 4 cặp bất đồng cùng chiều, kiểm định nhị thức chính xác không thể cho p nhỏ
hơn 0,125. n=81 không đủ lực, không phải hiệu ứng không tồn tại.

### Một lần duy nhất trên tập test, tham số chốt từ dev

Phép đo truy xuất không gọi LLM, và tập test có n=185 nên đủ lực. Tham số
`df<=10, alpha=0,30` chốt từ dev trước khi chạy.

| | chỉ BM25 | có kênh Event ID | McNemar |
| --- | ---: | ---: | --- |
| hit@8 | 44,9% (83/185) | **50,8%** (94/185) | hơn 13 / kém 2, **p = 0,00739** |
| hit@20 | 62,2% (115/185) | 63,8% (118/185) | hơn 4 / kém 1, p = 0,375 |

Một phép kiểm tra tính nhất quán quan trọng: mốc hit@20 ra đúng **62,2%
(115/185)**, trùng khít trần truy xuất tính độc lập từ file kết quả chạy thật ở
Mục 4.4. Khung đo này tái lập đúng con số chính thức.

### Đọc kết quả cho đúng

**Ở k=8 đây là cải thiện thật, có ý nghĩa thống kê** (p = 0,0074). Đó là kết quả
dương đầu tiên ở khâu truy xuất sau vector, lọc Tactic, Cross-encoder và trọng số
theo trường — bốn kết quả âm.

**Nhưng hệ thống dùng 20 ứng viên, và ở k=20 thì mức tăng chỉ 1,6 điểm, p = 0,375.**
Giải thích: kênh này sắp xếp lại phần đầu danh sách, mà phần lớn thứ nó đẩy lên
thì vốn đã nằm trong 20. Nên với cấu hình đang triển khai, lợi ích gần như không
có: 1,6 điểm trần nhân tỉ lệ chuyển đổi 47,0% là khoảng 0,8 điểm độ chính xác
đầu-cuối.

### Quyết định: KHÔNG đưa vào hệ thống, nhưng CÓ báo cáo

Không đưa vào vì ba lý do: lợi ích đầu-cuối ước tính 0,8 điểm, không đổi được kết
luận về ngưỡng; xác nhận nó cần một lượt LLM 2 giờ; và nó là cấu hình hậu nghiệm,
nghĩ ra sau khi đã mở Cổng 2.

Có báo cáo vì nó trả lời được một câu hỏi mà Mục 4.9.2 mới chỉ nêu ra: khoảng
cách từ vựng giữa Event ID và văn xuôi ATT&CK là **khắc phục được**, và cách khắc
phục là tách thành kênh đối sánh riêng có lọc độ hiếm — chứ không phải đánh lại
trọng số trong cùng một túi từ, cách đó đã đo và không ăn thua.

### Phụ lục cùng ngày — ca `evtx-0008` và giới hạn của mọi cách đối sánh từ vựng

Một cửa sổ thử trong lúc demo cho thấy rõ bản chất vấn đề. `evtx-0008`, nhãn
T1053.005 Scheduled Task, log có đúng một dòng quyết định:
`NewProcessName=C:\Windows\System32\at.exe`. Với người đọc thì `at.exe` là
lệnh tạo tác vụ định kỳ của Windows, bằng chứng nằm ngay đó. Nhãn đúng xếp
**hạng 167 trong 706**.

Hai nguyên nhân, và nguyên nhân thứ hai mới là nguyên nhân thật.

**Một, bộ tách từ phá hỏng tên tệp.** `RE_TOKEN = [a-z0-9]{2,}` tách
`C:\Windows\System32\at.exe` thành `['windows','system32','at','exe']`. Token
phân biệt nhất của cả cửa sổ biến thành `at` và `exe`, hai từ vô dụng. Các token
chung giữa truy vấn và đoạn tri thức, xếp theo IDF giảm dần, là
`['13','at','exe','security','windows','nguon']` — không token nào mang thông tin.

Đo mức đáng giá của việc sửa: 40/81 cửa sổ dev có tên tệp thực thi trong log,
nhưng chỉ 2 trong 26 cửa sổ trượt có cầu nối tên tệp mà BM25 không bắt được.
Trần nếu sửa: hit@20 từ 67,9% lên tối đa **70,4%**, tức khoảng +1,2 điểm đầu-cuối.

**Hai, ATT&CK và log gọi tên hai công cụ khác nhau cho cùng một kỹ thuật.** Đoạn
T1053.005 **không chứa** `at.exe`; nó chứa `schtasks`. Nên kể cả khi giữ nguyên
token `at.exe` thì vẫn không khớp được. Đây không phải lỗi cài đặt mà là khoảng
cách khái niệm giữa hai cách mô tả.

Đó chính là chỗ mà đối sánh từ vựng hết khả năng, và cũng là chỗ mà nhúng vector
lẽ ra phải giải quyết. Nhưng mục 5.x đã đo: trên bộ dữ liệu này
`nomic-embed-text` cho 22–27% so với 56,8% của BM25, p = 0,00004. Nghĩa là cả hai
họ phương pháp đều không bắc được cầu này — một bên vì không có từ chung, một bên
vì mô hình nhúng không hiểu được log thô.

**Tổng kết sáu hướng đã đo:** nhúng vector (âm), lọc Tactic (âm), Cross-encoder
(âm), nhồi phần phát hiện vào prompt (âm), trọng số theo trường (âm), kênh Event
ID (dương ở k=8 với p = 0,0074 nhưng chỉ +1,6 điểm ở k=20). Cộng thêm sửa bộ tách
từ thì được khoảng +1,2 điểm nữa. Cộng tất cả lại vẫn không đổi được kết luận về
ngưỡng 25,3% macro.

Kết luận cho chương hướng phát triển: cải thiện tiếp **không** nằm ở tinh chỉnh
đối sánh từ vựng, mà nằm ở một biểu diễn trung gian giữa log và ATT&CK — ví dụ
ánh xạ Event ID và tên tiến trình sang khái niệm hành vi trước khi truy xuất.

### Bổ sung 19/11 — độ chính xác ở mức Tactic, và nó đổi câu trả lời về ứng dụng

Technique là mức chấm chính, nhưng mức Tactic chưa từng được đo trên kết quả
chính thức. Đo bổ sung vì nó quyết định hệ thống dùng được vào việc gì.

| | mức Technique cha | mức Tactic |
| --- | ---: | ---: |
| A — không truy xuất | 2,16% | 15,68% |
| B′-20 | 29,19% | **43,24%** (KTC 95%: 36,3–50,4) |

McNemar ở mức Tactic: B′-20 đúng thêm 67 cửa sổ, sai thêm 16, **p = 1,39 × 10⁻⁸**.

Con số quan trọng hơn cho mục đích ứng dụng: **Tactic đúng có mặt trong 20 ứng
viên ở 170/185 cửa sổ, tức 91,9%**, trong khi Technique cha đúng chỉ 62,2%.

Khoảng cách 91,9% so với 62,2% nói rằng khâu truy xuất **định vị đúng vùng hành
vi gần như luôn luôn**, nhưng không phân biệt được Technique cụ thể trong vùng
đó. `evtx-0005` minh hoạ đúng hiện tượng: nhãn đúng T1047 Windows Management
Instrumentation ở hạng 26, còn T1546.003 Windows Management Instrumentation Event
Subscription — cùng nhóm WMI, khác Technique — ở hạng 5.

Hệ quả cho báo cáo: sản phẩm dùng được của hệ thống không phải câu trả lời đơn
lẻ mà là **danh sách ứng viên có kèm bằng chứng**. Đã thêm Mục 4.11 và Mục 5.5
"Khả năng ứng dụng ở thời điểm hiện tại" vào báo cáo; mục 5.5 cũ đổi thành 5.6.

### `evtx-0006` — ca lệch nhãn thứ ba, và là ca chứng minh được

Một cửa sổ thử trong lúc demo. Nhãn T1047 Windows Management Instrumentation,
**1023 sự kiện**. Chuỗi `wmi`, `wbem`, `wmic`, `win32_` xuất hiện **0 lần** trong
toàn bộ 1023 sự kiện.

Nội dung thật: 960 sự kiện 5145 truy cập chia sẻ (781 lần tới
`\\*\C$\Windows\assembly\NativeImages_...`), 4 sự kiện 4688 tạo `cmd.exe` và
`conhost.exe`, 1 sự kiện 1102 xóa nhật ký kiểm toán, và 9 sự kiện truy cập
`\\*\ADMIN$\__1619090610.0007844` — tên tệp dạng `__<dấu thời gian>` trên ADMIN$
là dấu vết đặc trưng của công cụ thực thi lệnh từ xa họ Impacket.

Nên hành vi mà nhãn mô tả nhiều khả năng đã xảy ra thật, nhưng lệnh WMI được ghi
ở kênh `Microsoft-Windows-WMI-Activity/Operational` — **không có trong tệp này**.
Nhật ký Security trên máy đích chỉ ghi hệ quả.

Hệ thống trả lời T1685.001 và T1685.005. Với sự kiện 1102 có mặt, đó là cách đọc
**đúng theo nghĩa đen** của bằng chứng được cung cấp.

**Kết luận: đây không phải lỗi khâu truy xuất hay khâu sinh.** Nhãn mô tả cơ chế
thực thi, hệ thống đọc nội dung quan sát được. Đây là ca thứ ba sau `evtx-0001`
và `evtx-0002`, và là ca chứng minh được chắc nhất vì từ khóa vắng mặt hoàn toàn
khỏi dữ liệu thô.

### Mức chặn 60 sự kiện: KHÔNG phải nguyên nhân ở ca này

Cửa sổ có 1023 sự kiện mà `SU_KIEN_TOI_DA = 60` nên prompt chỉ thấy 60. Giả
thuyết tự nhiên là bằng chứng WMI bị cắt mất. Đã kiểm bằng cách đọc không chặn:
từ khóa WMI vắng mặt ở **cả 1023** sự kiện, nên mức chặn không giấu đi gì liên
quan.

Nhưng mức chặn vẫn là một hạn chế đáng ghi vì lý do khác: 960 trong 1023 sự kiện
là cùng một mã 5145 lặp lại, nên 60 sự kiện lọt vào prompt gần như chỉ là bản sao
của nhau. Điều này phù hợp với phép đo rằng nhóm cửa sổ trên 60 sự kiện có hit@20
thấp nhất, 38,9%. Chưa chứng minh được quan hệ nhân quả từ một ca.

### 29/11 — Mục 5.2.4 và đánh số lại bảng Chương 5

Soạn Mục 5.2.4 "Tổng hợp các chỉ số cải tiến đo được", gồm hai bảng:
- Bảng 5.3: bảy phép so sánh trong nội bộ đề tài, kèm kiểm định (2,16% → 29,19%
  với p = 3,17e-12; Tactic 15,68% → 43,24% với p = 1,39e-8; mã không dùng được
  3,2% → 0,0%; sụp về một mã 81,8% → 20,5%; kênh Event ID hit@8 44,9% → 50,8%
  với p = 0,0074; mô hình 14b 9 đúng thêm / 0 sai thêm với p = 0,0039; văn bản
  phát hiện 54,3% → 56,8% với p = 0,79 chưa đạt ý nghĩa).
- Bảng 5.4: mười chỉ số báo cáo này đo mà công trình [1] không nêu. Đây là đối
  chiếu về phạm vi đo, không phải về hiệu năng — không thể so điểm số vì đề tài
  chưa từng chạy lại hệ thống của [1], và 94% Recall của họ với 29,19% của đề
  tài đo hai thứ khác nhau (xem Mục 2.2.1).

Lỗi tự gây ra và đã sửa: chèn Mục 5.2.4 vào trước Mục 5.3 làm số bảng Chương 5
chạy sai thứ tự tài liệu (5.1, 5.2, 5.4, 5.5, 5.3). Đã đánh số lại: bảng mới
thành 5.3 và 5.4, bảng "Các tính chất có giá trị ứng dụng" thành 5.5. Kiểm lại:
25 bảng có chú thích, không trùng số, thứ tự khớp thứ tự tài liệu. Thân bài
không tham chiếu bảng Chương 5 bằng số nên không có tham chiếu nào phải đổi.

Tệp `Báo cáo cuối kỳ.docx` đang bị Word khoá nên không ghi được (PermissionError,
không có byte nào bị ghi). Bản có Mục 5.2.4 xuất ra tên mới:
`Báo cáo cuối kỳ (bản cập nhật 29-11).docx` — 554 đoạn, 26 bảng, đã bật
updateFields để Word tự sinh lại mục lục. `Gửi GVHD/01 — Báo cáo cuối kỳ.docx`
đã đồng bộ theo bản này.

### 29/11 (tiếp) — Viết lại Mục 5.2.4 theo hướng đóng góp là phương pháp đo

Bỏ bản 5.2.4 cũ (hai bảng: "chỉ số cải tiến" và "Cadet không nêu"). Lý do: đóng
khung đóng góp bằng con số thì đề tài thua, vì 18,25% macro không đạt ngưỡng
25,3%. Bản mới khẳng định đóng góp nằm ở quy trình đo, và con số là kết quả của
việc áp dụng quy trình đó, không phải là đóng góp.

Cấu trúc bản mới:
- Lập luận: một con số độ chính xác tự nó không nói gì, vì nó phụ thuộc bốn
  quyết định thường không được nêu — mức gộp nhãn, rò rỉ nhãn, đường cơ sở đối
  chiếu, và ngưỡng đạt chọn trước hay sau khi thấy kết quả.
- Nêu rõ giới hạn của khẳng định: đề tài KHÔNG phát minh các bước đo này; đăng
  ký ngưỡng trước, chặn rò rỉ, đo đường cơ sở, bóc tách thành phần đều là thực
  hành chuẩn. Đóng góp hẹp hơn: áp dụng chúng vào bài toán ánh xạ log sang
  ATT&CK và công bố cả kết quả bất lợi.
- Bảng 5.3 (mới): chín bước đo, mỗi bước gồm mục đích, kết quả trên đề tài, và
  cột đối chiếu công trình [1] có nêu hay không. Bảng này gộp luôn nội dung của
  bảng "Cadet không nêu" cũ nên bảng đó bị bỏ.
- Đoạn riêng về lỗi định nghĩa hit@k do chính đề tài gây ra: 56,8%/79,0% tính
  trên danh sách đã gộp Technique cùng cha, so với 53,1%/67,9% trên danh sách
  thực đưa vào lời nhắc. Chênh 11 điểm ở k=20; 67,9% trùng khít trần của cấu
  hình chính thức. Dạng sai sót không để lại dấu hiệu.
- Bảng 5.4: bảy thay đổi đo được trong nội bộ đề tài, năm có ý nghĩa thống kê,
  hai không đạt và được giữ lại đúng như đo được.
- Ba khẳng định về phương pháp: đo trần truy xuất trước khi đầu tư vào khâu
  sinh; tách lỗi theo khâu để biết sửa ở đâu; soát nhãn của cửa sổ bị dự đoán
  sai để phân biệt lỗi hệ thống với lỗi nhãn.

Sai sót tự phát hiện khi kiểm tham chiếu chéo: viết "ba trường hợp lệch nhãn
trình bày ở Mục 4.4" — sai, 4.4 là phân rã lỗi, đúng phải là Mục 4.9.3. Đã sửa.
Mục 2.2.1 kiểm lại là đúng.

Kiểm lại tệp: 559 đoạn, 26 bảng, 25 bảng có chú thích, không trùng số, thứ tự
bảng Chương 5 khớp thứ tự tài liệu (5.1 đến 5.5).

Kiểm chồng chéo sau khi viết: Mục 5.2.2 ("Các phép đo bổ sung so với công trình
[1]") và 5.2.3 ("Kỷ luật phương pháp") đã nói phần lớn nội dung Bảng 5.3 bằng
văn xuôi. Không bỏ hai mục đó, vì mỗi mục có chi tiết bảng không chứa: 5.2.2 có
quan hệ ngược về mật độ nhật ký (67,5% xuống 38,9%), ví dụ at.exe so với
schtasks, evtx-0006, và mức Tactic 91,9%; 5.2.3 có khoá sha256, tệp đánh dấu mở
tập kiểm tra, và việc lưu mã commit cùng mã băm cấu hình trong từng tệp kết quả.
Thay vào đó đổi tiêu đề 5.2.4 thành "Tổng hợp: quy trình đo như một đóng góp" và
thêm đoạn dẫn nhập nói rõ mục này không nêu nội dung mới mà gom 5.2.1 đến 5.2.3
thành một bảng. Tệp sau cùng: 560 đoạn, 26 bảng.

### 29/11 (tiếp) — Mục 5.2.5: những gì đề tài bổ sung cho hướng của [1]

Phân vai để không trùng hai mục đã có: Mục 2.2.4 và Mục 5.2.2 nói về bổ sung
PHƯƠNG PHÁP ĐO; Mục 5.2.5 mới nói về bổ sung HIỂU BIẾT BÀI TOÁN. Tiêu chí phân
biệt là có dùng lại được ngay hay không — quy trình đo thì người khác phải tự áp
dụng lại, còn tám phát hiện dưới đây là con số đã đo xong.

Bảng 5.5 (mới), ba cột gồm phát hiện / con số / dùng lại được vào việc gì:
trần truy xuất 62,2%; khoảng cách từ vựng at.exe so với schtasks với mã đúng xếp
167/706; mức Tactic 43,24% và 91,9% có mặt trong ứng viên; ba nhãn sai trong bộ
dữ liệu công khai (evtx-0006: nhãn T1047 nhưng "wmi" xuất hiện 0 lần trong 1023
sự kiện, 960 sự kiện là EventID 5145); mật độ nhật ký 67,5% xuống 38,9% với
Fisher p = 0,248; năm hướng cải tiến âm kèm p; bẫy đo hit@k trên nhãn phân cấp
79,0% so với 67,9%; điểm dữ liệu đầu thấp phổ tài nguyên (7 tỉ tham số, CPU,
15,25 GB RAM, không GPU).

Ghi rõ giới hạn hiệu lực: tất cả đo trên một bộ dữ liệu, chỉ nhật ký Windows,
185 cửa sổ, một mô hình, một phương pháp truy xuất; trong điều kiện của [1] thì
là giả thuyết cần kiểm lại, không phải kết luận đã thiết lập.

Bảng cũ "Các tính chất có giá trị ứng dụng" dồn từ 5.5 xuống 5.6. Kiểm lại: 26
bảng có chú thích, không trùng số, thứ tự khớp thứ tự tài liệu; 567 đoạn, 27
bảng; mọi tham chiếu "Mục x.y" trong báo cáo đều trỏ tới tiêu đề tồn tại.

### 29/11 (tiếp) — Chuẩn hóa đánh số tiêu đề và cỡ chữ

Triệu chứng: tiêu đề hiện số hai lần ("3.3.4 3.3.4.", "CHAPTER 3. Chương 3.").
Chẩn đoán: styles.xml gắn w:numPr vào Heading1 đến Heading9 (cùng numId=1) nên
Word tự sinh số, trong khi 82/88 tiêu đề đã có số gõ tay; bộ đếm tự động còn
lệch với số gõ tay. Chọn hướng bỏ số tự động, giữ số gõ tay, vì mọi tham chiếu
chéo trong báo cáo bám theo số gõ tay.

Đã làm trên "Báo cáo cuối kỳ (bản cập nhật 29-11).docx", có sao lưu kèm so mã
băm trước khi sửa:
- Gỡ w:numPr khỏi 9 định nghĩa style Heading.
- Gỡ w:numPr ở cấp đoạn trên 11 đoạn tiêu đề.
- Cắt 9 liên kết w:pStyle trỏ ngược từ numbering.xml về Heading1-9. Không làm
  bước này thì Word có thể gắn số lại khi áp dụng lại style.
- docDefaults w:sz và w:szCs: 24 nửa-điểm thành 26, tức 12pt thành 13pt. Chỗ
  12pt nằm ở nội dung bảng (style Normal không khai báo cỡ nên rơi về mặc định);
  thân bài vốn đã 13pt vì style "Nội dung văn bản" tự đặt. Không có run nào bị
  đặt cứng cỡ 12.
- Dời w:updateFields từ vị trí 0 (sai lược đồ, do lần chèn bằng regex trước đó)
  về đứng trước w:hdrShapeDefaults.

Kiểm tra sau khi sửa: 1077 đoạn và 27 bảng không đổi; chữ toàn văn không đổi;
0 đoạn và 0 style còn numPr; docDefaults 13pt; không còn run nào 12pt; chỉ một
tiêu đề không bắt đầu bằng số là "Tài liệu tham khảo", đúng như mong đợi.

### 30/11 — Sinh 5 hình cho báo cáo, và ba số liệu KHÔNG tái lập được

Sinh 5 hình vào `Báo Cáo/Hình/`, PNG 300 DPI, DejaVu Serif (Liberation Serif
thiếu dấu tiếng Việt), thang xám cộng gạch chéo để in trắng đen đọc được:
Hình 3.1 kiến trúc, Hình 3.2 quy trình đo, Hình 4.1 phân rã lỗi, Hình 4.2 so
sánh A với B′-20, Hình 4.3 đường cong hit@k. Mọi số trên hình tính trực tiếp từ
`results/20261112-B20-evtx-test-s1.json`, không gõ tay.

Tái lập ĐÚNG: A 2,16% và B20 29,19% micro mức cha, giống nhau cả 3 lượt; Tactic
A 15,68% và B20 43,24%, tính lại từ kill_chain_phases của STIX 20.1; Tactic đúng
có mặt trong 20 ứng viên 170/185 = 91,9%; trần truy xuất 115/185 = 62,2%; tỉ lệ
chuyển đổi khâu sinh 54/115 = 47,0%; mất 37,8% ở truy xuất và 33,0% ở sinh.

KHÔNG tái lập được, ba chỗ, cần sửa trong báo cáo:

1. hit@k. Báo cáo viết "79,0% nếu gộp Technique cùng cha so với 67,9% trên danh
   sách thực đưa vào lời nhắc, chênh 11 điểm ở k=20". Tính lại từ results:
   tập phát triển thô 53,1% ở k=8 và 67,9% ở k=20; gộp cha 56,8% ở k=8 và 67,9%
   ở k=20. Ở k=20 HAI CÁCH TÍNH BẰNG NHAU, và phải bằng nhau vì danh sách chỉ có
   20 phần tử nên gộp rồi cắt 20 là lấy hết. Con số 79,0% không có trong results,
   muốn có phải chạy lại chay_bm25 với pool lớn hơn 20. Ngoài ra 67,9% là trần
   của TẬP PHÁT TRIỂN; trần của cấu hình chính thức trên tập kiểm tra là 62,2%.
   Khác biệt thật chỉ nằm ở k=8: 53,1% so với 56,8%, chênh 3,7 điểm.

2. Sụp về một mã, cấu hình B20. Báo cáo ghi 20,5%. Thực tế T1685.001 chiếm
   37/185 = 20,0%, giống nhau cả ba lượt. Con số A 81,8% thì ĐÚNG, là trung bình
   của 82,16 / 81,62 / 81,62.

3. Mật độ nhật ký. Báo cáo ghi "67,5% ở nhóm một sự kiện xuống 38,9% ở nhóm trên
   sáu mươi sự kiện". Tính lại theo tỉ lệ truy xuất đúng: 69,0% (20/29) ở nhóm
   một sự kiện, 68,6% (48/70) nhóm 2-5, 59,3% (32/54) nhóm 6-20, 58,8% (10/17)
   nhóm 21-60, 33,3% (5/15) nhóm trên 60. Đã thử nhiều cách chia nhóm và cả
   thước đo độ chính xác cuối thay vì truy xuất, không cách nào ra 67,5%/38,9%.

### 30/11 (tiếp) — ĐÍNH CHÍNH: ba "lỗi" hôm nay là tôi tính sai, báo cáo đúng

Đã khôi phục báo cáo về nguyên trạng sau khi sửa nhầm. Cả ba chỗ tôi báo là sai
đều tái lập được khi dùng ĐÚNG định nghĩa của báo cáo:

1. Mật độ nhật ký 67,5% xuống 38,9%: ĐÚNG. Đo trên toàn bộ 266 cửa sổ (dev 81 +
   test 185) với nhóm 1 / 2-3 / 4-10 / 11-60 / >60, cho đúng 67,5 / 68,4 / 64,6 /
   62,0 / 38,9. Tôi đã sai vì đo trên 185 cửa sổ kiểm tra với cách chia nhóm khác.

2. Sụp về một mã 20,5%: ĐÚNG. Đây là tỉ lệ cửa sổ CÓ CHỨA mã phổ biến nhất, tức
   38/185 = 20,54%. Có 9 cửa sổ dự đoán nhiều hơn một mã nên con số này khác với
   cách đếm theo pred[0] (37/185 = 20,0%) mà tôi đã dùng.

3. hit@k 56,8% và 79,0%: ĐÚNG. Mục 3.8.1 định nghĩa rõ cách thứ hai là gộp
   sub-technique cùng cha TRƯỚC KHI CẮT, tức lấy 20 Technique cha phân biệt đầu
   tiên từ bảng xếp hạng sâu hơn. src/measure/retrieval.py lấy k_lay=50 rồi mới
   gộp và cắt. Chạy lại `python3 -m src.measure.retrieval dev` cho hit@8 cha
   56,8% và hit@20 cha 79,0%, khớp từng chữ số. Tôi sai vì chỉ gộp trong 20 ứng
   viên đã cắt, nên tất nhiên ra bằng nhau ở k=20.

Bài học: trước khi kết luận một số liệu trong báo cáo là sai, phải đọc định
nghĩa của chính báo cáo và tìm hàm đo tương ứng trong src/, chứ không tự dựng
lại phép đo từ results/ rồi so.

### 30/11 (tiếp) — Chèn 5 hình vào báo cáo

Chèn vào `Báo cáo cuối kỳ (bản cập nhật 29-11).docx`, có sao lưu trước:
- Hình 3.1 Kiến trúc hệ thống, cuối Mục 3.1
- Hình 3.2 Quy trình đo và các cổng kiểm soát, cuối Mục 3.12
- Hình 4.1 Độ chính xác của hai cấu hình, cuối Mục 4.1
- Hình 4.2 Phân rã lỗi theo khâu, trong Mục 4.4
- Hình 4.3 Đường cong hit@k danh sách thô, trong Mục 4.4

Ảnh đặt trong đoạn style "Hình ảnh", căn giữa, rộng 14 cm; chú thích đặt DƯỚI
ảnh, style "Tên hình". Đổi tên tệp cho khớp thứ tự tài liệu: biểu đồ so sánh
thành 4.1, phân rã lỗi thành 4.2. Thêm mục DANH MỤC HÌNH ngay sau DANH MỤC
BẢNG, dùng trường TOC lọc theo style "Tên hình", và bật updateFields.

Lỗi tự phát hiện và sửa: Hình 3.2 lần đầu rơi vào sau tiêu đề Chương 4 do mốc
chèn tìm theo "4.1." thay vì theo tiêu đề chương; đã chuyển về trước tiêu đề
Chương 4. Kiểm lại: 6 ảnh trong tài liệu (5 hình cộng logo trang bìa), 667 đoạn,
27 bảng, 5 chú thích đúng thứ tự mục.

### 30/11 (tiếp) — Dọn mã nguồn và hoàn tất tiêu đề chuẩn

Phát hiện: hôm 29/11 chỉ sửa tiêu đề cho src/ và tests/ (36 tệp), bỏ sót 81 tệp
còn lại. Quét lại toàn bộ: 117 tệp .py, 36 có tiêu đề chuẩn, 81 thiếu hoàn toàn,
0 tệp sai cấu trúc một phần.

Đã làm:
- Thêm tiêu đề chuẩn cho 6 tệp __init__.py và tests/conftest.py. Các __init__.py
  vốn rỗng nên phần "File này tạo ra để" ghi vai trò đánh dấu gói và nhóm mô-đun.
- Xóa 74 kịch bản thăm dò ở thư mục gốc (01_ đến 80_) và 8 tệp .bak, tổng 685 KB,
  theo yêu cầu. Trước khi xóa đã kiểm: không tệp nào được báo cáo cuối kỳ nhắc
  tên, không tệp nào xuất hiện trong docs/README.md, không bị configs/ tham
  chiếu. Chỉ có một tham chiếu duy nhất là câu ghi chú trong
  src/phieu_soat_nhan.py nhắc 64_tao_phieu_gan_nhan.py; đã sửa câu đó thành
  "kịch bản tạo phiếu gán nhãn giai đoạn giữa kỳ" để không trỏ tới tệp đã xóa.

Kết quả: còn 43 tệp .py, cả 43 đều có tiêu đề chuẩn, tất cả biên dịch được.
Thư mục gốc không còn tệp .py hay .bak nào.

CẦN LÀM BẰNG TAY: commit và đẩy thay đổi này lên git.

### 30/11 (tiếp) — Sửa lỗi Danh mục bảng và Danh mục hình trống

Triệu chứng: cả hai danh mục hiện "No table of contents entries found." dù tài
liệu có 26 đoạn style "Tên bảng" và 5 đoạn style "Tên hình".

Nguyên nhân: trường mục lục viết dấu phân cách bằng CHẤM PHẨY
    TOC \h \z \t "Tên bảng;1"
trong khi word/settings.xml khai báo w:listSeparator = "," (và
w:decimalSymbol = "."). Word không tách được chuỗi thành cặp tên style và cấp
nên coi như không có style nào khớp. Lỗi này có từ hôm 29/11, khi dựng lại
trường mục lục sau sự cố xoá nhầm.

Đã sửa: đổi dấu chấm phẩy thành dấu phẩy ở cả hai trường, có sao lưu trước.
    TOC \h \z \t "Tên bảng,1"
    TOC \h \z \t "Tên hình,1"
Lưu ý khi sửa: trường Danh mục hình đã được Word chuyển thành <w:fldSimple
w:instr="..."> nên dấu nháy nằm trong thuộc tính và bị mã hoá thành &quot;.
Cách thay thế theo chuỗi 'Tên bảng;1' -> 'Tên bảng,1' xử lý được cả hai dạng,
còn cách khớp nguyên cụm có dấu nháy thì chỉ bắt được trường thứ nhất.

Kiểm lại: không còn dấu ; trong trường danh mục, updateFields đã bật, 26 đoạn
"Tên bảng" và 5 đoạn "Tên hình" nguyên vẹn, 667 đoạn, 27 bảng, 6 ảnh.

CẦN LÀM BẰNG TAY: mở Word, Ctrl+A rồi F9, chọn cập nhật toàn bộ, rồi lưu.
