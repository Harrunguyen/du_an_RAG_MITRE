# Lịch sử chia tập dev/test — bộ EVTX

Mọi lần đổi tập test phải ghi ở đây. Không đổi sau khi đã mở tập test (Cổng 2).

## v1 — 08/11/2026

- dev 31 / test 235
- sha256 tập test: `84eb8a5fa513a87c117d0cfbfd9e695a089e3b7fa4c2212b4fbe0ca217dbff3a`
- Manifest bản này nằm trong git, commit `6e69838`.

## v2 — 11/11/2026 (đang dùng)

- dev 81 / test 185
- sha256 tập test: `187ffbdfe95e181fc47021819122863286c3208e66c502eef750d89f35eefdeb`
- Phân tầng theo Technique, seed `20261111`, chạy lại được bằng
  `python -m src.chia_tap`.
- Cả 62 Technique đều còn ít nhất một cửa sổ trong tập test, nên macro tính được
  cho mọi lớp. 40/62 Technique có mặt trong dev.

### Vì sao đổi

Tập dev cũ chỉ có 31 cửa sổ. Khoảng tin cậy Wilson 95% cho hit@8 mức Technique
cha là 34,8–68,0 — rộng ±17 điểm. Chỉnh siêu tham số truy xuất trên một tập như
vậy là chỉnh theo nhiễu.

### Vì sao được phép đổi

**Tập test chưa được mở lần nào.** Tính đến thời điểm đổi, chưa có phép đo nào
của hệ thống chạy trên tập test: `labels/GATE2_DA_MO.txt` không tồn tại, và
`src/run.py` từ chối chạy `--split test`. Các mốc tầm thường có chạy trên cả 266
cửa sổ, nhưng chúng đo thuộc tính của dữ liệu chứ không chọn siêu tham số nào,
nên không làm hỏng tập test.

Sau khi mở Cổng 2 thì không được đổi nữa, kể cả khi kết quả xấu.
