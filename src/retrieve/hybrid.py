"""Ghep cac khau truy xuat lai theo cau hinh.

Nam cong tac cua muc 6.5 doc o day, khong rai ra nhieu script:
    retrieval.mode        none | flat | hierarchical
    retrieval.n_tactics   so Tactic giu lai o che do phan cap
    retrieval.probe_depth so Technique do o buoc hai
    retrieval.rerank      co xep hang lai bang Cross-encoder khong
    retrieval.top_techniques so ung vien cuoi cung dua vao prompt
"""
from ..kb import build as kb
from .bm25 import BM25
from .tactic_filter import LocTactic, hop_nhat_rrf


class TruyXuat:
    def __init__(self, dung_vector=False, in_ra=True):
        self.kho = kb.nap()
        self.ma = [d["ma"] for d in self.kho]
        self.tactics = [set(d["tactics"]) for d in self.kho]
        self.bm = BM25([d["van_ban"] for d in self.kho])
        self.vector_kho = None
        self.loc = None
        if dung_vector:
            from . import vector as vt
            self.vector_kho = vt.nhung_kho(self.kho, in_ra=in_ra)
            self.vector_tactic = [
                vt._chuan_hoa(vt.nhung(t["van_ban"])) for t in kb.nap_tactic()]
        else:
            self.vector_tactic = None

    def _thu_tu_co_so(self, truy_van):
        """Bang xep hang toan kho: BM25, hoac RRF cua BM25 va vector."""
        bm = [i for i, _ in self.bm.xep_hang(truy_van, None)]
        if self.vector_kho is None:
            return bm
        from . import vector as vt
        vec = [i for i, _ in vt.xep_hang(truy_van, self.vector_kho, k=None)]
        return hop_nhat_rrf([bm, vec])

    def truy_xuat(self, truy_van, cfg):
        """Tra ve (danh_sach_ma_ung_vien, thong_tin_phu)."""
        r = cfg["retrieval"]
        if r["mode"] == "none":
            return [], {"tactic_da_chon": []}

        thu_tu = self._thu_tu_co_so(truy_van)
        da_chon = []

        if r["mode"] == "hierarchical":
            if self.loc is None:
                self.loc = LocTactic(self.vector_tactic)
            da_chon = self.loc.chon(truy_van, r["n_tactics"])
            giu = set(da_chon)
            thu_tu = [i for i in thu_tu if self.tactics[i] & giu]

        thu_tu = thu_tu[:r["probe_depth"]] if r["probe_depth"] else thu_tu

        if r["rerank"]:
            from .rerank import xep_lai
            thu_tu = xep_lai(truy_van, [self.kho[i] for i in thu_tu], thu_tu)

        ra = [self.ma[i] for i in thu_tu[:r["top_techniques"]]]
        return ra, {"tactic_da_chon": da_chon, "sau_khi_loc": len(thu_tu)}
