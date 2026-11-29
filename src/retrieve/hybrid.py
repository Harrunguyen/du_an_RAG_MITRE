# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Ghép các khâu truy xuất lại theo tệp cấu hình
    2. Chọn giữa truy xuất phẳng và truy xuất phân cấp
    3. Giới hạn độ sâu của bước xếp hạng lại

Ghi chú:
    Ghep cac khau truy xuat lai theo cau hinh.

    Nam cong tac cua muc 6.5 doc o day, khong rai ra nhieu script:
        retrieval.mode           none | flat | hierarchical
        retrieval.n_tactics      so Tactic giu lai o che do phan cap
        retrieval.probe_depth    so Technique do o buoc hai
        retrieval.rerank         co xep hang lai bang Cross-encoder khong
        retrieval.top_techniques so ung vien cuoi cung dua vao prompt

    Co the chay HOAN TOAN NGOAI TUYEN neu da co bo dem vector (xem
    src/retrieve/vector.py: nhung_kho, nhung_tactic, nhung_cua_so). Nho vay moi thi
    nghiem xep hang chay duoc ma khong can goi Ollama lan nao nua.
"""
from ..kb import build as kb
from .bm25 import BM25
from .tactic_filter import LocTactic, hop_nhat_rrf


class TruyXuat:
    def __init__(self, dung_vector=False, in_ra=True, ngoai_tuyen=False):
        """ngoai_tuyen=True: chi doc bo dem, khong goi Ollama; thieu dem thi bao loi."""
        self.kho = kb.nap()
        self.ma = [d["ma"] for d in self.kho]
        self.tactics = [set(d["tactics"]) for d in self.kho]
        self.bm = BM25([d["van_ban"] for d in self.kho])
        self.vector_kho = None
        self.vector_tactic = None
        self.loc = None

        if dung_vector:
            from . import vector as vt
            if ngoai_tuyen:
                import json
                dem_kho = vt.duong_dem("kho")
                dem_tac = vt.duong_dem("tactic")
                for ten, dem in (("kho", dem_kho), ("Tactic", dem_tac)):
                    if not dem.exists():
                        raise SystemExit(
                            "Thieu bo dem vector %s (%s).\n"
                            "Chay mot lan tren may co Ollama:\n"
                            "    python -m src.retrieve.vector" % (ten, dem))
                self.vector_kho = json.loads(
                    dem_kho.read_text(encoding="utf-8"))["vector"]
                self.vector_tactic = json.loads(
                    dem_tac.read_text(encoding="utf-8"))["vector"]
            else:
                self.vector_kho = vt.nhung_kho(self.kho, in_ra=in_ra)
                self.vector_tactic = vt.nhung_tactic(in_ra=in_ra)

    def _thu_tu_co_so(self, truy_van, q_vec=None, nguon="rrf"):
        """Bang xep hang toan kho. nguon: 'bm25' | 'vector' | 'rrf'."""
        bm = [i for i, _ in self.bm.xep_hang(truy_van, None)]
        if self.vector_kho is None or q_vec is None or nguon == "bm25":
            return bm
        from . import vector as vt
        vec = [i for i, _ in vt.xep_hang_tu_vector(q_vec, self.vector_kho)]
        if nguon == "vector":
            return vec
        return hop_nhat_rrf([bm, vec])

    def truy_xuat(self, truy_van, cfg, q_vec=None, nguon="rrf",
                  truy_van_rerank=None, ten_rerank=None):
        """Tra ve (danh_sach_ma_ung_vien, thong_tin_phu).

        q_vec: vector truy van da nhung san. Co no thi khong goi Ollama.
        """
        r = cfg["retrieval"]
        if r["mode"] == "none":
            return [], {"tactic_da_chon": [], "sau_khi_loc": 0}

        thu_tu = self._thu_tu_co_so(truy_van, q_vec, nguon)
        da_chon = []

        if r["mode"] == "hierarchical":
            if self.loc is None:
                self.loc = LocTactic(self.vector_tactic)
            da_chon = self.loc.chon(truy_van, r["n_tactics"], q_vec, nguon)
            giu = set(da_chon)
            thu_tu = [i for i in thu_tu if self.tactics[i] & giu]

        if r["probe_depth"]:
            thu_tu = thu_tu[:r["probe_depth"]]

        if r["rerank"]:
            # Chi xep hang lai mot nhom dau co gioi han. Nem ca 697 ung vien vao
            # Cross-encoder la sai ve nguyen tac (no la buoc tinh chinh, khong
            # phai buoc tim) va da do duoc la rat hai: hit@8 56,8% -> 14,8%.
            from .rerank import xep_lai
            sau = r.get("rerank_depth") or 50
            dau, duoi = thu_tu[:sau], thu_tu[sau:]
            thu_tu = xep_lai(truy_van_rerank or truy_van,
                             [self.kho[i] for i in dau], dau,
                             ten_mo_hinh=ten_rerank) + duoi

        return [self.ma[i] for i in thu_tu[:r["top_techniques"]]], {
            "tactic_da_chon": da_chon, "sau_khi_loc": len(thu_tu)}
