"""Loc theo Tactic: buoc dau cua che do truy xuat phan cap.

Y tuong: thay vi do thang 706 Technique, truoc het chon n_tactics Tactic co kha
nang nhat (15 lua chon), roi chi do trong so Technique thuoc cac Tactic do. Vua
nhanh hon vua bot nhieu — gia thuyet nay chinh la cai muc 7.2 dat ra de kiem.

Rui ro da biet: neu buoc chon Tactic sai thi Technique dung bi loai ngay tu dau
va khong bao gio quay lai duoc. Ham duoi tra ve ca danh sach Tactic da chon de
do rieng ti le "chon dung Tactic", tach khoi ti le "tim dung Technique".
"""
from ..kb import build as kb
from .bm25 import BM25


class LocTactic:
    def __init__(self, vector_tactic=None):
        self.tactic = kb.nap_tactic()
        self.ma = [t["ma"] for t in self.tactic]
        self.bm = BM25([t["van_ban"] for t in self.tactic])
        self.vector = vector_tactic

    def chon(self, truy_van, n_tactics):
        """Tra ve danh sach ma Tactic duoc chon, nhieu nhat n_tactics."""
        xh = self.bm.xep_hang(truy_van, None)
        if self.vector:
            from . import vector as vt
            xh_v = vt.xep_hang(truy_van, self.vector, k=None)
            xh = hop_nhat_rrf([[i for i, _ in xh], [i for i, _ in xh_v]])
            xh = [(i, 0.0) for i in xh]
        return [self.ma[i] for i, _ in xh[:n_tactics]]


def hop_nhat_rrf(cac_thu_tu, k0=60):
    """Hop nhat nhieu bang xep hang bang Reciprocal Rank Fusion.

    diem(i) = tong cua 1/(k0 + thu_hang(i)) tren moi bang. Khong can chuan hoa
    diem giua hai he khac thang do, nen it tham so va kho sai.
    """
    diem = {}
    for thu_tu in cac_thu_tu:
        for hang, i in enumerate(thu_tu, 1):
            diem[i] = diem.get(i, 0.0) + 1.0 / (k0 + hang)
    return sorted(diem, key=lambda i: -diem[i])
