# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Kiểm tra logic ràng buộc câu trả lời theo bằng chứng
    2. Bảo đảm mã đúng nhưng ngoài danh sách ứng viên vẫn bị loại

Ghi chú:
    Kiem logic grounding (muc 6.7 mo rong).

    Grounding la thu quyet dinh con so "RAG co ich khong" co y nghia hay khong:
    khong co no thi mo hinh doc ra mot ma dung tu tri nho chu khong phai tu bang
    chung, va phep so cau hinh A voi cac cau hinh RAG tro nen vo nghia.

    Chay:  python tests/test_grounding.py      hoac   pytest tests/
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from src.generate import ground  # noqa: E402

UV = ["T1078", "T1059", "T1003.001"]


def test_json_thuan():
    p, bc, loi = ground.rang_buoc('{"techniques":["T1078"],"evidence":["x"]}', UV)
    assert p == ["T1078"] and bc == ["x"] and loi is None


def test_boc_trong_khoi_ma():
    s = '```json\n{"techniques": ["T1059"], "evidence": []}\n```'
    p, _bc, loi = ground.rang_buoc(s, UV)
    assert p == ["T1059"], (p, loi)


def test_co_loi_dan_truoc_sau():
    s = 'Sure! Here is my answer:\n{"techniques": ["T1078"], "evidence": []}\nHope that helps.'
    p, _bc, _l = ground.rang_buoc(s, UV)
    assert p == ["T1078"], p


def test_loai_ma_ngoai_danh_sach():
    """Day la hanh vi quan trong nhat: ma dung nhung khong co trong ung vien
    van phai bi loai, vi no den tu tri nho chu khong tu bang chung."""
    s = '{"techniques": ["T1055", "T1078"], "evidence": []}'
    p, _bc, loi = ground.rang_buoc(s, UV)
    assert p == ["T1078"], p
    assert loi and "T1055" in loi, loi


def test_danh_sach_rong_khac_voi_that_bai():
    p, _bc, loi = ground.rang_buoc('{"techniques": [], "evidence": []}', UV)
    assert p == [] and loi is None, (p, loi)
    p2, _bc2, loi2 = ground.rang_buoc('xin loi toi khong biet', UV)
    assert p2 is None and loi2, (p2, loi2)


def test_khong_ung_vien_thi_khong_loc():
    """Cau hinh A khong co ung vien nen khong rang buoc duoc."""
    p, _bc, loi = ground.rang_buoc('{"techniques": ["T1055"], "evidence": []}', [])
    assert p == ["T1055"] and loi is None


def test_ma_sai_dinh_dang_bi_bo():
    p, _bc, _l = ground.rang_buoc('{"techniques": ["T107", "khong biet", "T1078"]}', UV)
    assert p == ["T1078"], p


def test_chu_thuong_van_nhan():
    p, _bc, _l = ground.rang_buoc('{"techniques": ["t1078"]}', UV)
    assert p == ["T1078"], p


if __name__ == "__main__":
    from _chay import chay

    print("test_grounding.py")
    sys.exit(chay(dict(globals())))
