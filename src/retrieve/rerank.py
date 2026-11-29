# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Xếp hạng lại ứng viên bằng mô hình Cross-encoder
    2. Cho phép chọn mô hình xếp hạng để so sánh

Ghi chú:
    Xep hang lai bang Cross-encoder (ms-marco-TinyBERT).

    Khac biet voi truy xuat hai thap: truy xuat nhung truy van va tai lieu rieng roi
    so sanh, con Cross-encoder doc CA CAP cung luc nen bat duoc quan he tinh te hon.
    Doi lai no cham, nen chi chay tren danh sach da rut gon (probe_depth).

    Cau hinh C0 tat khau nay. Hieu so C' tru C0 chinh la dong gop cua Cross-encoder.
"""
TEN_MO_HINH = "cross-encoder/ms-marco-TinyBERT-L-2-v2"
DAI_TOI_DA = 2000

# Mo hinh nen BERT nen chi doc duoc 512 token. Voi van ban truy van dai 2.200 ky
# tu, phan no THUC SU nhin thay la khuc dau: dong tieu de va mot hai su kien dau
# — tuc la phan khuon, it thong tin nhat. Day la mot cach giai thich cu the cho
# ket qua do ngay 11/11/2026: rerank cang sau cang hai (56,8% -> 46,9% -> 35,8%
# -> 23,5% khi xep lai top-20, 50, 100).
GIOI_HAN_TOKEN_XAP_XI = 512

_cache = {}


def _nap(ten=None):
    ten = ten or TEN_MO_HINH
    if ten not in _cache:
        try:
            from sentence_transformers import CrossEncoder
        except ImportError:
            raise SystemExit(
                "Thieu sentence-transformers cho khau xep hang lai.\n"
                "    pip install sentence-transformers\n"
                "Hoac do voi cau hinh C0 (rerank: false) de bo qua khau nay.")
        _cache[ten] = CrossEncoder(ten)
    return _cache[ten]


def xep_lai(truy_van, cac_muc, chi_so, ten_mo_hinh=None):
    """cac_muc: danh sach muc kho (co 'van_ban'); chi_so: chi so goc tuong ung.

    Tra ve chi_so da sap xep lai theo diem Cross-encoder giam dan.
    """
    if not cac_muc:
        return []
    m = _nap(ten_mo_hinh)
    tv = truy_van[:DAI_TOI_DA]
    cap = [(tv, muc["van_ban"][:DAI_TOI_DA]) for muc in cac_muc]
    diem = m.predict(cap)
    return [c for _, c in sorted(zip(diem, chi_so), key=lambda x: -x[0])]
