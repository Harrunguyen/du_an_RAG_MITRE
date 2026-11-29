# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Tách từ và loại bỏ các từ quá phổ biến
    2. Cài đặt BM25 và xếp hạng toàn bộ kho theo một truy vấn

Ghi chú:
    Truy xuat theo BM25. Tu viet, khong them phu thuoc.

    BM25 la mot ham xep hang dua tren tan suat tu: tu hiem ma xuat hien trong ca
    truy van lan tai lieu thi cong diem nhieu, tai lieu dai bi phat bot.
"""
import math
import re
from collections import Counter

RE_TOKEN = re.compile(r"[a-z0-9]{2,}")

# Tu qua pho bien, bo di cho do nhieu.
DUNG_TU = {
    "the", "and", "for", "that", "this", "with", "can", "may", "are", "was",
    "has", "have", "been", "from", "into", "such", "they", "them", "their",
    "its", "not", "but", "all", "any", "one", "two", "use", "used", "using",
    "via", "also", "will", "when", "then", "than", "which", "these", "those",
    "other", "more", "most", "some", "only", "example", "adversaries",
    "adversary", "attacker", "attackers",
}

K1 = 1.5
B = 0.75


# ------------------------------------------------------------------------
# 1. Tách từ và loại bỏ các từ quá phổ biến
# ------------------------------------------------------------------------
def tach_tu(s):
    return [t for t in RE_TOKEN.findall(str(s).lower()) if t not in DUNG_TU]


# ------------------------------------------------------------------------
# 2. Cài đặt BM25 và xếp hạng toàn bộ kho theo một truy vấn
# ------------------------------------------------------------------------
class BM25:
    def __init__(self, tai_lieu):
        """tai_lieu: danh sach chuoi van ban."""
        self.tui = [Counter(tach_tu(d)) for d in tai_lieu]
        self.dai = [sum(t.values()) for t in self.tui]
        self.tb = (sum(self.dai) / len(self.dai)) if self.dai else 0.0
        n = len(self.tui)
        df = Counter()
        for t in self.tui:
            df.update(t.keys())
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

    def diem(self, truy_van):
        tu = tach_tu(truy_van)
        ra = [0.0] * len(self.tui)
        for w in set(tu):
            idf = self.idf.get(w)
            if idf is None:
                continue
            for i, tui in enumerate(self.tui):
                f = tui.get(w, 0)
                if not f:
                    continue
                chuan = 1 - B + B * (self.dai[i] / self.tb if self.tb else 1)
                ra[i] += idf * f * (K1 + 1) / (f + K1 * chuan)
        return ra

    def xep_hang(self, truy_van, k=None):
        """Tra ve danh sach (chi_so, diem) giam dan."""
        d = self.diem(truy_van)
        thu_tu = sorted(range(len(d)), key=lambda i: -d[i])
        if k:
            thu_tu = thu_tu[:k]
        return [(i, d[i]) for i in thu_tu]
