# Cấu hình đã khoá — khoá ngày 12/11/2026, trước khi mở Cổng 2

Sau thời điểm này **không sửa bất kỳ dòng nào dưới đây**. Nếu buộc phải sửa, phải
ghi vào đây lý do, ngày, và chấp nhận rằng mọi số đo trên tập test trước đó không
còn dùng được.

## Hai cấu hình sẽ chạy trên tập test

| | A | B′-20 |
| --- | --- | --- |
| tệp | `configs/A.yaml` | `configs/B20.yaml` |
| truy xuất | không | BM25 phẳng |
| ứng viên đưa vào prompt | 0 | 20 |
| lọc Tactic | không | không |
| xếp hạng lại | không | không |
| mô hình | qwen2.5:7b | qwen2.5:7b |
| temperature | 0 | 0 |
| num_ctx | 8192 | 8192 |
| num_predict | 300 | 300 |
| seed | 1, 2, 3 | 1, 2, 3 |

## Vì sao từng lựa chọn, kèm bằng chứng

- **Không dùng nhúng vector.** Mục 5.9: BM25 56,8% so với vector 22–27% hit@8
  mức cha, p = 0,00004. Trộn RRF cũng không nâng được.
- **Không lọc Tactic.** Mục 5.7: hit@8 tăng đơn điệu theo độ lỏng của bộ lọc tới
  tận n_tactics=15, mà 15 nghĩa là không lọc.
- **Không xếp hạng lại.** Mục 5.9: hai mô hình, hai cách dựng truy vấn, ba độ
  sâu — không cấu hình nào vượt được không-rerank. Tốt nhất 54,3% so với 56,8%,
  p = 0,79, và chậm hơn 300 lần.
- **20 ứng viên thay vì 8.** Đo trên dev: 8 cho 22,2% micro, 20 cho 28,4%.
  McNemar p = 0,1797, **chưa đạt p < 0,05**. Chọn 20 vì cơ chế chứ không vì điểm
  số: tỉ lệ chuyển đổi gần như không đổi (41,9% so với 41,8%), nên độ chính xác
  bám sát trần của khâu truy xuất, và 20 cho trần cao hơn (67,9% so với 53,1%).
  Đã dựng `configs/B50.yaml` nhưng **không dùng**: 171 giây mỗi cửa sổ, ba lượt
  trên test là 26 giờ, vượt ngân sách.
- **Giữ qwen2.5:7b.** Đổi mô hình là đổi đối tượng nghiên cứu và mất tính so sánh
  với báo cáo giữa kỳ.
- **Ba lần lặp.** Nguyên tắc mục 7.3: thiếu thời gian thì cắt cấu hình, không bao
  giờ cắt số lần lặp.

## Những gì đã dò trên tập dev, khai báo đầy đủ

Để người đọc tự đánh giá rủi ro khớp quá vào dev:

- `n_tactics`: 1, 2, 3, 4, 5, 6, 8, 10, 15 (ở khâu truy xuất, không gọi LLM)
- nguồn xếp hạng: BM25, vector, RRF, có và không tiền tố nhiệm vụ
- xếp hạng lại: hai mô hình × hai dạng truy vấn × ba độ sâu
- `top_techniques`: 8 và 20 (có gọi LLM, 2 lượt dev đầy đủ)

Phần lớn phép dò nằm ở khâu truy xuất và **không** gọi LLM, nên không đụng tới
cách mô hình trả lời. Chỉ có `top_techniques` được chọn bằng kết quả đầu-cuối.
