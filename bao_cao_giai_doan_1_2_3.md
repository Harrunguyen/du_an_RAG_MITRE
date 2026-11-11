# Báo cáo Kết quả Nghiên cứu — Giai đoạn 1, 2, 3

**Đề tài:** Xây dựng hệ thống trợ lý AI hỗ trợ phân tích log và ánh xạ kỹ thuật tấn công theo MITRE ATT&CK sử dụng kiến trúc RAG phân cấp

---

## Tóm tắt

Nghiên cứu xây dựng một pipeline RAG (Retrieval-Augmented Generation) phân cấp nhằm tự động hóa việc phân tích log an ninh mạng và ánh xạ hành vi sang khung MITRE ATT&CK. Hệ thống được xây dựng qua 3 giai đoạn: (1) chuẩn bị dữ liệu và Ground Truth, (2) chunking và index tri thức vào ChromaDB, (3) xây dựng Hybrid Retrieval, Hierarchical Retrieval và Grounded Prompting. Kết quả thực nghiệm trên 72 phiên Ground Truth (60 benign, 12 tấn công C2 thật) cho thấy hệ thống đề xuất đạt **F1 = 0.458**, vượt trội so với baseline không RAG (F1 = 0.286) và baseline RAG không phân cấp (F1 = 0.296), chủ yếu nhờ giảm 58% tỷ lệ báo động giả. Nghiên cứu cũng phát hiện và khắc phục 2 hạn chế quan trọng của kiến trúc RAG khi áp dụng cho dữ liệu an ninh mạng: (a) embedding ngữ nghĩa thất bại với dữ liệu dạng số/CSV thuần túy (IoC, log mạng thô), và (b) khó khăn trong phân biệt các Technique cùng Tactic (sibling techniques).

---

## Giai đoạn 1: Chuẩn bị Dữ liệu và Ground Truth

### 1.1. Nguồn dữ liệu

| Nguồn | Vai trò | Quy mô |
|---|---|---|
| Splunk BOTS v2 | Log tấn công chính (Windows Event/Sysmon/Palo Alto Traffic) | 93.482 dòng đã chuẩn hóa |
| MITRE ATT&CK Enterprise (STIX) | Tri thức Tactic/Technique/Mitigation | 15 Tactic, 222 Technique, 475 Sub-technique |
| NIST SP 800-61 | Hướng dẫn ứng phó sự cố | Đã làm sạch lỗi cấu trúc bảng do trích xuất PDF |
| AlienVault OTX | Chỉ báo tấn công (IoC) bổ sung | 312 IoC từ 4 Pulse đã thẩm định thủ công |
| Mordor/OTRF | Tập kiểm định độc lập (có nhãn sẵn) | 6 dataset, phủ T1110/T1190/T1059 |

### 1.2. Xây dựng Cơ sở tri thức MITRE ATT&CK

Toàn bộ 697 Technique được tổ chức thành cây 3 tầng **Tactic → Technique → Sub-technique** dựa trên quan hệ `subtechnique-of` trong dữ liệu STIX gốc, kèm Mitigation liên kết qua quan hệ `mitigates`. Số liệu thu được (15 Tactic, 222 Technique cấp 1, 475 Sub-technique) khớp chính xác với công bố chính thức của MITRE (phiên bản ATT&CK v19, 04/2026).

### 1.3. Xác định phạm vi tấn công thật trong BOTS v2

Do BOTS v2 là dữ liệu mô phỏng gồm phần lớn log nền (benign), việc xác định đúng bằng chứng tấn công đòi hỏi điều tra trực tiếp trên Splunk thay vì suy đoán. Sau nhiều vòng kiểm chứng (loại bỏ các đầu mối "PowerShell Empire" và "Scheduled Task" do không đủ bằng chứng khi truy vết đến tận cùng — cả hai đều là hoạt động hợp pháp: script health-check của Splunk TA và tác vụ lên lịch mặc định của Microsoft Office), nghiên cứu xác nhận được bằng chứng tấn công thật duy nhất: **4 host nội bộ** (`10.0.1.100/101`, `10.0.2.107/109`) kết nối SSL/443 lặp lại đều đặn (~12–21 giây/lần) tới địa chỉ ngoài `45.77.65.211` trong khoảng 25–26/08/2017 — mẫu hình đặc trưng của **C2 beaconing**, được gán nhãn `T1071.001` (Application Layer Protocol: Web Protocols).

### 1.4. Ground Truth

Bộ Ground Truth cuối cùng gồm **72 phiên**: 60 phiên benign (đã xác minh bằng chứng cụ thể — tiến trình Splunk Forwarder, Symantec AV, Office ClickToRun, đăng nhập NTLM tự tham chiếu) và 12 phiên tấn công C2 thật. Tỷ lệ benign chiếm đa số phản ánh đúng đặc điểm "kim trong đống rơm" của dữ liệu SOC thực tế.

---

## Giai đoạn 2: Chunking và Index Tri thức

### 2.1. Chiến lược chunking theo từng loại dữ liệu

| Nguồn | Chiến lược | Kết quả |
|---|---|---|
| MITRE ATT&CK | Hierarchical Parent-Child (Tactic = Parent, Technique/Sub-technique = Child) | 15 + 697 document |
| NIST 800-61 | Theo mục/bảng; mỗi dòng bảng phân loại (Table 3-2/3-3/3-4) tách thành 1 chunk atomic | 65 chunk (12 bảng + 53 văn bản) |
| IoC | Mỗi indicator = 1 chunk | 312 chunk |
| Log (BOTS v2) | Sliding-window có overlap (window 10 phút, bước trượt 5 phút) | 3.747 chunk |

### 2.2. Phát hiện quan trọng: giới hạn của Vector Search với dữ liệu số/CSV

Thực nghiệm truy vấn đúng 1 địa chỉ IoC đã biết (`45.77.65.211`) cho thấy **vector search không trả về chính nó**, chỉ trả về các IP "trông giống về mặt chữ" — do embedding hiểu theo ngữ nghĩa văn bản, không phân biệt được giá trị số chính xác. Cùng vấn đề tái diễn khi log traffic mạng (Palo Alto CSV) được đưa thẳng dạng thô vào chunk: cả embedding lẫn LLM đều khó nhận diện ngữ nghĩa. Giải pháp áp dụng: (a) chuyển log traffic CSV thành **câu tóm tắt ngôn ngữ tự nhiên** trước khi chunking, (b) xác lập yêu cầu bắt buộc dùng **Hybrid Search** (không chỉ Vector) cho Giai đoạn 3.

---

## Giai đoạn 3: Hybrid Retrieval, Hierarchical Retrieval và Grounded Prompting

### 3.1–3.2. Hybrid Search và Hierarchical Retrieval

Hybrid Search kết hợp BM25 (khớp từ khóa chính xác) và Vector Search (khớp ngữ nghĩa), chuẩn hóa điểm theo giá trị lớn nhất của từng loại. Thực nghiệm xác nhận: với truy vấn IoC chính xác, **BM25 khắc phục hoàn toàn** hạn chế của vector-only, kể cả trong kịch bản vector bị nhiễu nghiêm trọng (chênh lệch điểm giả lập gần 10 lần). Hierarchical Retrieval (lọc Tactic trước, Technique sau) đạt **100% Tactic Top-2 Accuracy** trên 12 phiên tấn công thật.

### 3.3–3.4. Context Assembly, Grounded Prompting và Triage Gate

Cơ chế Grounded Prompting ép LLM chỉ được chọn Technique trong danh sách ứng viên đã Retrieval; câu trả lời ngoài danh sách bị tự động ghi đè thành `"Uncertain"`. Thực nghiệm ban đầu phát hiện tỷ lệ báo động giả rất cao (chấp nhận gần như mọi log benign là tấn công) do Retrieval bị "đánh lừa" bởi từ vựng hành chính chung chung (SYSTEM, Service, Account, Token). Giải pháp bổ sung **Triage Gate** — một bước LLM tiền kiểm tra tính khả nghi trước khi đưa log vào Hierarchical Retrieval.

### 3.5. Kết quả so sánh 3 cấu hình (trên toàn bộ 72 phiên Ground Truth)

| Chỉ số | A. Baseline (không RAG) | B. Flat-RAG (không phân cấp) | **C. Full Pipeline** |
|---|---|---|---|
| Detection Precision | 0,167 | 0,174 | **0,306** |
| Detection Recall | 1,000 | 1,000 | 0,917 |
| **Detection F1** | 0,286 | 0,296 | **0,458** |
| True Negative (đúng benign) | 0/60 | 3/60 | **35/60** |
| False Positive | 60 | 57 | **25** |
| Technique Accuracy (chính xác tuyệt đối) | 0/12 | 0/12 | 0/12 |

**Diễn giải:** Cấu hình đề xuất (C) giảm 58% lượng báo động giả so với baseline, đồng thời vẫn giữ Recall cao (91,7%) — minh chứng định lượng trực tiếp cho mục tiêu giảm "alert fatigue" của đề tài. Technique Accuracy tuyệt đối bằng 0 ở cả 3 cấu hình cho thấy hạn chế nằm ở tầng phân biệt chi tiết, không ảnh hưởng khả năng phát hiện nhị phân.

### 3.6. Phân tích sâu Technique Accuracy (RQ2, RQ4)

Đo riêng Top-3 Retrieval Accuracy (không qua LLM) trên 12 phiên tấn công cho kết quả: **Tactic Top-2 = 100%**, nhưng **Technique Top-3 = 0%** — Retrieval luôn trả về đúng 3 Technique cố định (`T1205`, `T1090`, `T1568`), không đổi qua mọi phiên. Thử nghiệm bổ sung Reranking (Flashrank, mở rộng pool lên top-10 trước khi xếp hạng lại) **không cải thiện** kết quả (vẫn 0%), dù thành phần ứng viên có thay đổi — cho thấy vấn đề nằm ở **độ phủ của Retrieval ban đầu**, không phải ở khâu xếp hạng.

---

## Thảo luận và Hạn chế

1. **Phân biệt Technique cùng Tactic (sibling techniques)** là hạn chế cốt lõi chưa giải quyết được bằng Hybrid Search + Reranking tổng quát. Kết quả này khớp với thách thức đã ghi nhận trong nghiên cứu H-TechniqueRAG, vốn phải xây dựng cơ chế Reranking nhận biết Tactic chuyên biệt — nằm ngoài phạm vi đồ án hiện tại.
2. **Dữ liệu BOTS v2 (2017)** phản ánh TTPs tấn công của một giai đoạn cũ; khả năng tổng quát hóa cho kỹ thuật tấn công hiện đại chưa được kiểm chứng.
3. **Bất đồng ngôn ngữ**: `nomic-embed-text` cho kết quả retrieval kém đáng kể khi truy vấn bằng tiếng Việt so với tiếng Anh — hệ thống hiện chỉ tối ưu cho pipeline toàn tiếng Anh (khớp bản chất log gốc).
4. **Phạm vi thực nghiệm RQ1**: baseline A vẫn nhận log đã qua sliding-window chunking sẵn, chưa tách biệt hoàn toàn ảnh hưởng của riêng bước chunking so với xử lý log thô từng dòng.
5. **Test-retest reliability** cho Ground Truth (đối chiếu 2 lần gán nhãn độc lập) chưa được thực hiện đầy đủ do giới hạn nhân sự (đồ án 1 người).

## Kết luận

Cả 3 giai đoạn đã hoàn thành với kết quả định lượng đầy đủ cho RQ1–RQ4. Kiến trúc Hierarchical RAG kết hợp Hybrid Search và Grounded Prompting (có Triage Gate) chứng minh hiệu quả rõ rệt ở bài toán phát hiện nhị phân (F1 tăng 60% so với baseline), đồng thời bộc lộ trung thực hạn chế ở bài toán phân loại Technique chi tiết — một hướng nghiên cứu mở phù hợp cho công trình tiếp theo.
