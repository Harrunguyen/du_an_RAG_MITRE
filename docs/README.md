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
