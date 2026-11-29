# Tiêu chí gán nhãn — đọc trước cả lượt 1 và lượt 2

**Đây là tài liệu quan trọng nhất của phép đo kappa.** Kappa không đo bạn gán
đúng hay sai; nó đo **tiêu chí có đủ rõ để chính bạn lặp lại sau sáu tuần hay
không**. Nếu lượt 2 bạn áp dụng một bộ quy tắc khác, kappa sẽ thấp, và đó là kết
luận đúng: tiêu chí chưa đủ rõ.

Vì vậy: đọc file này trước mỗi lượt, và **đừng sửa nó** giữa hai lượt. Muốn sửa
thì ghi rõ ngày và lý do ở cuối, rồi coi như bắt đầu lại từ lượt 1.

## Việc cần làm

Mỗi dòng trong `kappa_luotN.csv` là một cửa sổ log. Cột `nhan_tang1` cho sẵn
**một** Technique — đó là nhãn lấy từ tên thư mục của bộ dữ liệu, coi như đúng.

Câu hỏi của bạn là: **cửa sổ này còn thể hiện Technique nào khác nữa không?**

Đọc văn bản cửa sổ trong `labels/kappa_cua_so/<window_id>.txt`, rồi điền:

| cột | điền gì |
| --- | --- |
| `technique_bo_sung` | mã ATT&CK bổ sung, phân cách bằng dấu `;`. Không có thì ghi `khong` |
| `do_chac` | `cao`, `vua`, hoặc `thap` |
| `ghi_chu` | một câu ngắn: dựa vào dấu hiệu nào |
| `so_phut` | số phút bạn mất cho dòng này |

## Quy tắc

1. **Chỉ ghi Technique mà bằng chứng trong cửa sổ này ủng hộ.** Không suy diễn
   từ bối cảnh tấn công nói chung. Câu hỏi là "log này cho thấy gì", không phải
   "kẻ tấn công có lẽ đã làm gì".

2. **Mức Technique cha, trừ khi bằng chứng chỉ rõ sub-technique.** Thấy
   PowerShell chạy thì ghi `T1059.001`; chỉ thấy một tiến trình con bất thường
   mà không rõ bộ thông dịch nào thì ghi `T1059`.

3. **Không lặp lại `nhan_tang1`.** Nếu không thấy gì thêm, ghi `khong`. Đó là
   câu trả lời hợp lệ và thường gặp — đừng cố tìm cho ra thêm.

4. **Tối đa ba Technique bổ sung mỗi cửa sổ.** Nhiều hơn thế thường là đang
   liệt kê mọi thứ có thể thay vì phán đoán.

5. **`do_chac = thap` là được phép và hữu ích.** Những dòng này sẽ được đo riêng.

6. **Tra cứu ATT&CK thoải mái** tại attack.mitre.org. Đó là tra tài liệu, không
   phải nhờ máy gán hộ.

## Không được làm

- **Không mở file lượt trước.** Lượt 2 phải gán như chưa từng thấy. Đây là điều
  kiện để kappa có nghĩa.
- **Không xem đầu ra của hệ thống** — không mở `results/`, không chạy
  `src.run` trên các cửa sổ này. Nhãn nhiễm thì mọi con số đánh giá hỏng theo.
- **Không mở thư mục `data/raw/evtx/`.** Tên tệp ở đó gần như chính là đáp án:
  mốc tầm thường đọc tên tệp đạt 31,2% macro.
- **Không sửa cột `nhan_tang1`.** Thấy nó sai thì ghi vào `ghi_chu`, đừng sửa.

## Thời gian

50 cửa sổ, khoảng 2–3 phút mỗi cửa sổ, tổng chừng hai tiếng rưỡi. Chia nhiều
buổi được, miễn là trong cùng một tuần để tiêu chí không trôi.

## Lịch

- **Lượt 1**: càng sớm càng tốt. Đây là việc duy nhất trong đồ án bị ràng buộc
  bởi lịch chứ không phải công sức.
- **Lượt 2**: ít nhất sáu tuần sau lượt 1. Chạy
  `python -m src.tao_phieu_kappa --luot 2` để sinh phiếu mới — cùng 50 cửa sổ
  nhưng khác thứ tự.
- Xong lượt 2 thì tính kappa giữa hai lượt, diễn giải theo thang Landis & Koch.

## Phải viết gì trong báo cáo

Gọi đúng tên: **đồng thuận nội bộ của một người gán** (intra-rater), không được
viết thành đồng thuận giữa hai người. Kèm câu hạn chế: nó chứng minh tiêu chí
đủ rõ để lặp lại, **không** chứng minh nhãn đúng — một người hiểu sai một
Technique sẽ hiểu sai giống nhau ở cả hai lượt và vẫn cho kappa cao.

## Mẫu được chọn thế nào

50 cửa sổ rút ngẫu nhiên từ `manifest_evtx.csv`, hạt giống `20261112`, cố định ở
cả hai lượt. Thứ tự dòng xáo bằng hạt giống khác nhau: 101 cho lượt 1, 202 cho
lượt 2. Danh sách cố định lưu ở `labels/kappa_mau_50.csv`.
