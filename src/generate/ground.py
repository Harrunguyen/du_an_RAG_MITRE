# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Tách phần JSON ra khỏi câu trả lời của mô hình
    2. Loại mọi mã Technique không nằm trong danh sách ứng viên

Ghi chú:
    enforce_grounding: tu choi cau tra loi khong tua vao bang chung da dua vao.

    Hai viec:
      1. tach JSON ra khoi cau tra loi, ke ca khi mo hinh boc them loi dan;
      2. loai moi ma Technique KHONG nam trong danh sach ung vien.

    Viec thu hai moi la grounding that. Khong co no thi mo hinh co the doc ra mot ma
    dung ma no nho duoc chu khong phai doc duoc tu bang chung, va con so do khong
    tra loi duoc cau hoi "RAG co ich khong".
"""
import json
import re

RE_MA = re.compile(r"\bT\d{4}(?:\.\d{3})?\b")


# ------------------------------------------------------------------------
# 1. Tách phần JSON ra khỏi câu trả lời của mô hình
# ------------------------------------------------------------------------
def tach_json(dau_ra):
    """Tra ve dict, hoac None neu khong tach duoc."""
    if not dau_ra:
        return None
    s = dau_ra.strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.M).strip()
    try:
        d = json.loads(s)
        return d if isinstance(d, dict) else None
    except Exception:
        pass
    # thu lay khoi { ... } dai nhat
    i, j = s.find("{"), s.rfind("}")
    if 0 <= i < j:
        try:
            d = json.loads(s[i:j + 1])
            return d if isinstance(d, dict) else None
        except Exception:
            pass
    return None


# ------------------------------------------------------------------------
# 2. Loại mọi mã Technique không nằm trong danh sách ứng viên
# ------------------------------------------------------------------------
def rang_buoc(dau_ra, ung_vien):
    """Tra ve (pred, bang_chung, loi).

    pred la None khi khong doc duoc cau tra loi — khong bao gio tra ve danh sach
    rong de thay cho that bai, vi hai thu do phai dem rieng (xem muc 6.6: mot
    luot loi ghi error va pred null, khong bo dong do di).
    """
    d = tach_json(dau_ra)
    if d is None:
        thay = sorted(set(RE_MA.findall(dau_ra or "")))
        if not thay:
            return None, [], "khong tach duoc JSON va khong thay ma nao"
        return None, [], "khong tach duoc JSON (co thay ma: %s)" % ",".join(thay[:5])

    tho = d.get("techniques")
    if not isinstance(tho, list):
        return None, [], "truong 'techniques' khong phai danh sach"

    bang_chung = [str(x) for x in (d.get("evidence") or []) if x]
    ma = [str(x).strip().upper() for x in tho if str(x).strip()]
    ma = [m for m in ma if RE_MA.fullmatch(m)]

    if not ung_vien:
        return ma, bang_chung, None

    cho_phep = set(ung_vien)
    giu = [m for m in ma if m in cho_phep]
    bo = [m for m in ma if m not in cho_phep]
    loi = None
    if bo:
        loi = "bo %d ma ngoai danh sach ung vien: %s" % (len(bo), ",".join(bo[:5]))
    return giu, bang_chung, loi
