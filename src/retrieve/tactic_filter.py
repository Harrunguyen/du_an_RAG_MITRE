# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Chọn một số Tactic liên quan nhất với cửa sổ nhật ký
    2. Lọc không gian Technique theo các Tactic đã chọn

Ghi chú:
    Loc theo Tactic: buoc dau cua che do truy xuat phan cap.

    Y tuong: thay vi do thang 706 Technique, truoc het chon n_tactics Tactic co kha
    nang nhat trong 15, roi chi do trong so Technique thuoc cac Tactic do.

    Rui ro da biet, va da do duoc (muc 5.7): neu buoc chon Tactic sai thi Technique
    dung bi loai ngay tu dau va khong co duong quay lai. Vi vay ham chon() tra ve
    ca danh sach Tactic da chon, de do rieng ti le "chon dung Tactic" tach khoi ti
    le "tim dung Technique".
"""
from ..kb import build as kb
from .bm25 import BM25


def hop_nhat_rrf(cac_thu_tu, k0=60):
    """Hop nhat nhieu bang xep hang bang Reciprocal Rank Fusion.

    diem(i) = tong 1/(k0 + thu_hang(i)) tren moi bang. Khong phai chuan hoa diem
    giua hai he khac thang do, nen it tham so va kho sai.
    """
    diem = {}
    for thu_tu in cac_thu_tu:
        for hang, i in enumerate(thu_tu, 1):
            diem[i] = diem.get(i, 0.0) + 1.0 / (k0 + hang)
    return sorted(diem, key=lambda i: -diem[i])


class LocTactic:
    def __init__(self, vector_tactic=None):
        self.tactic = kb.nap_tactic()
        self.ma = [t["ma"] for t in self.tactic]
        self.bm = BM25([t["van_ban"] for t in self.tactic])
        self.vector = vector_tactic

    def chon(self, truy_van, n_tactics, q_vec=None, nguon="rrf"):
        """Tra ve danh sach ma Tactic duoc chon, nhieu nhat n_tactics.

        nguon: 'bm25' | 'vector' | 'rrf'. Mac dinh rrf khi co ca hai.
        """
        bm = [i for i, _ in self.bm.xep_hang(truy_van, None)]
        if self.vector is None or q_vec is None or nguon == "bm25":
            thu_tu = bm
        else:
            from . import vector as vt
            vec = [i for i, _ in vt.xep_hang_tu_vector(q_vec, self.vector)]
            thu_tu = vec if nguon == "vector" else hop_nhat_rrf([bm, vec])
        return [self.ma[i] for i in thu_tu[:n_tactics]]
