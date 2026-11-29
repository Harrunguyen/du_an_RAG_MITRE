# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Khoảng tin cậy Wilson cho một tỉ lệ
    2. Kiểm định McNemar chính xác cho thiết kế cặp đôi
    3. Kiểm định Fisher chính xác và hệ số Cohen kappa

Ghi chú:
    Kiem dinh thong ke.

    Dung dung cho tung tinh huong:
      - wilson()   : khoang tin cay cho mot ti le. Luon di kem moi con so phan tram,
                     nhat la khi n nho.
      - mcnemar()  : so HAI cau hinh tren CUNG mot tap cua so. Day la phep so theo
                     CAP, manh hon so hai ti le roi rac.
      - fisher()   : so hai ti le tren hai tap DOC LAP.
      - kappa()    : do dong thuan giua hai lan gan nhan (muc 3.3).
"""
import math
from collections import Counter


def wilson(k, n, z=1.96):
    """Khoang tin cay Wilson 95% cho ti le k/n. Tra ve (thap, cao)."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    giua = p + z * z / (2 * n)
    bien = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((giua - bien) / d, (giua + bien) / d)


def _nhi_thuc_doi(b, c):
    """p hai phia cua kiem dinh nhi thuc chinh xac voi p0 = 0,5."""
    n = b + c
    if n == 0:
        return 1.0
    tong = sum(math.comb(n, i) for i in range(0, min(b, c) + 1))
    p = 2.0 * tong / (2 ** n)
    return min(1.0, p)


def mcnemar(b, c):
    """McNemar chinh xac. b, c la so cap bat dong:
    b = A dung / B sai, c = A sai / B dung. Tra ve (p, b, c)."""
    return _nhi_thuc_doi(b, c), b, c


def mcnemar_tu_ket_qua(dung_a, dung_b):
    """Nhan hai danh sach 0/1 cung do dai, cung thu tu cua so."""
    if len(dung_a) != len(dung_b):
        raise ValueError("hai danh sach phai cung do dai va cung thu tu cua so")
    b = sum(1 for x, y in zip(dung_a, dung_b) if x and not y)
    c = sum(1 for x, y in zip(dung_a, dung_b) if y and not x)
    return mcnemar(b, c)


def fisher(a, b, c, d):
    """Fisher chinh xac hai phia cho bang 2x2 [[a, b], [c, d]]."""
    n = a + b + c + d
    hang1, cot1 = a + b, a + c

    def pr(x):
        return (math.comb(hang1, x) * math.comb(n - hang1, cot1 - x)
                / math.comb(n, cot1))

    p_qs = pr(a)
    thap = max(0, cot1 - (n - hang1))
    cao = min(hang1, cot1)
    return min(1.0, sum(pr(x) for x in range(thap, cao + 1)
                        if pr(x) <= p_qs + 1e-12))


def kappa(a, b):
    """Cohen's kappa giua hai danh sach nhan cung do dai."""
    if len(a) != len(b):
        raise ValueError("hai danh sach phai cung do dai")
    n = len(a)
    if n == 0:
        return 0.0
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def doc_kappa(k):
    """Thang Landis & Koch."""
    for nguong, ten in ((0.0, "khong dong thuan"), (0.21, "yeu"), (0.41, "vua"),
                        (0.61, "kha"), (0.81, "rat tot")):
        if k < nguong:
            break
        ten_cuoi = ten
    return ten_cuoi


def phan_tram(k, n):
    """Chuoi '51,6% (KTC 95%: 34,8-68,0)' de dua thang vao bao cao."""
    t, c = wilson(k, n)
    return "%.1f%% (KTC 95%%: %.1f-%.1f)" % (100 * k / n, 100 * t, 100 * c)
