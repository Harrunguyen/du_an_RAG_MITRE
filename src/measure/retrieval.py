# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Đo chất lượng khâu truy xuất, tách rời khỏi khâu sinh
    2. So sánh các nguồn xếp hạng: BM25, vector và hợp nhất RRF
    3. Quét tham số lọc Tactic và độ sâu xếp hạng lại

Ghi chú:
    Do khau truy xuat, tach roi khoi khau sinh (muc 7.2, tuan 5).

    Khong goi LLM nen chay nhanh va quet duoc nhieu cau hinh. Neu Hit@k da thap thi
    loi nam o truy xuat chu khong phai o mo hinh, va sua dung cho do.

    Hit@k  : ti le cua so co nhan dung nam trong k ung vien dau.
    MRR    : trung binh nghich dao thu hang cua nhan dung (0 neu khong co trong danh sach).
"""
import statistics as st


def hit_at_k(xep_hang, nhan_dung, k):
    return 1 if nhan_dung in xep_hang[:k] else 0


def nghich_dao_thu_hang(xep_hang, nhan_dung):
    try:
        return 1.0 / (xep_hang.index(nhan_dung) + 1)
    except ValueError:
        return 0.0


def do(cac_xep_hang, cac_nhan, cac_k=(1, 3, 5, 8, 20)):
    """cac_xep_hang: danh sach cac danh sach ma Technique, da xep giam dan."""
    ra = {}
    for k in cac_k:
        ra["hit@%d" % k] = st.mean(
            hit_at_k(x, n, k) for x, n in zip(cac_xep_hang, cac_nhan))
    ra["mrr"] = st.mean(
        nghich_dao_thu_hang(x, n) for x, n in zip(cac_xep_hang, cac_nhan))
    ra["n"] = len(cac_nhan)
    return ra


def in_bang(ten, kq):
    print("%-22s n=%-4d  %s" % (
        ten, kq["n"],
        "  ".join("%s=%.1f%%" % (k, 100 * v) for k, v in kq.items()
                  if k.startswith("hit")) + "  MRR=%.3f" % kq["mrr"]))


# --- chay truc tiep: do khau truy xuat tren tap dev -------------------------
def chay_bm25(split="dev", k_lay=50, in_ra=True):
    """Do BM25 don thuan tren mot tap. Chua co vector, chua loc Tactic,
    chua xep hang lai — day la moc duoi cua khau truy xuat."""
    import csv
    import io

    from .. import paths
    from ..kb import build as kb
    from ..normalize import evtx
    from ..retrieve.bm25 import BM25
    from . import stats as st

    kho = kb.nap()
    ma = [d["ma"] for d in kho]
    bm = BM25([d["van_ban"] for d in kho])

    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        dong = [r for r in csv.DictReader(f) if r["split"] == split]
    if not dong:
        raise SystemExit("khong co cua so nao voi split=%s" % split)

    cac_k = (1, 3, 5, 8, 20)
    hit = {"ma": dict.fromkeys(cac_k, 0), "cha": dict.fromkeys(cac_k, 0)}
    mrr = {"ma": [], "cha": []}
    for r in dong:
        vb = evtx.chuan_hoa(paths.tep_cua_so(r))
        thu = [ma[i] for i, _ in bm.xep_hang(vb, k_lay)]
        cha = []
        for m in thu:
            c = m.split(".")[0]
            if c not in cha:
                cha.append(c)
        for k in cac_k:
            hit["ma"][k] += r["technique"] in thu[:k]
            hit["cha"][k] += r["technique_parent"] in cha[:k]
        mrr["ma"].append(nghich_dao_thu_hang(thu, r["technique"]))
        mrr["cha"].append(nghich_dao_thu_hang(cha, r["technique_parent"]))

    n = len(dong)
    if in_ra:
        print("BM25 don thuan, tap %s (n=%d)." % (split, n))
        print("Chua co vector, chua loc Tactic, chua xep hang lai.\n")
        print("%-8s %-30s %-30s" % ("", "ma day du", "muc Technique cha"))
        for k in cac_k:
            print("%-8s %-30s %-30s" % ("hit@%d" % k,
                                        st.phan_tram(hit["ma"][k], n),
                                        st.phan_tram(hit["cha"][k], n)))
        print("%-8s %-30s %-30s" % ("MRR", "%.3f" % (sum(mrr["ma"]) / n),
                                    "%.3f" % (sum(mrr["cha"]) / n)))
    return hit, mrr, n


if __name__ == "__main__":
    import sys
    chay_bm25(sys.argv[1] if len(sys.argv) > 1 else "dev")


def so_sanh(split="dev", dung_vector=False, bo_rerank=False, nguon="rrf",
            in_ra=True):
    """So cac cau hinh truy xuat tren cung mot tap, cung mot thu tu cua so.

    Cung thu tu la dieu kien de dung McNemar theo cap.

    dung_vector=True doc BO DEM vector (kho, Tactic, va tung cua so) nen chay
    duoc hoan toan ngoai tuyen, khong goi Ollama. Thieu dem thi bao loi kem lenh
    can chay.

    nguon: 'bm25' | 'vector' | 'rrf' — chon nguon xep hang de so rieng tung khau.
    """
    import csv
    import io as _io

    from .. import config, paths
    from ..normalize import evtx
    from ..retrieve.hybrid import TruyXuat
    from . import stats as st

    tx = TruyXuat(dung_vector=dung_vector, in_ra=in_ra, ngoai_tuyen=dung_vector)
    with _io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        dong = [r for r in csv.DictReader(f) if r["split"] == split]

    dem_q = {}
    if dung_vector:
        from ..retrieve import vector as vt
        dem_q = vt.nap_dem_cua_so()
        thieu = [r["window_id"] for r in dong if r["window_id"] not in dem_q]
        if thieu:
            raise SystemExit(
                "Thieu vector cua %d cua so (vi du %s).\n"
                "Chay tren may co Ollama:\n"
                "    python -m src.retrieve.vector --cua-so %s"
                % (len(thieu), thieu[0], split))

    ten_cau_hinh = ["B", "C", "C0"]          # A khong truy xuat nen khong do o day
    cfg = {}
    for t in ten_cau_hinh:
        c, _ = config.doc(paths.CONFIGS / ("%s.yaml" % t))
        if bo_rerank:
            c["retrieval"]["rerank"] = False
        c["retrieval"]["top_techniques"] = max(20, c["retrieval"]["top_techniques"])
        cfg[t] = c

    van_ban = [evtx.chuan_hoa(paths.tep_cua_so(r)) for r in dong]

    kq = {t: {"hit8_ma": [], "hit8_cha": [], "tactic_dung": []} for t in ten_cau_hinh}
    for r, vb in zip(dong, van_ban):
        q = dem_q.get(r["window_id"]) if dung_vector else None
        for t in ten_cau_hinh:
            ung_vien, phu = tx.truy_xuat(vb, cfg[t], q_vec=q, nguon=nguon)
            cha = []
            for m in ung_vien:
                c = m.split(".")[0]
                if c not in cha:
                    cha.append(c)
            kq[t]["hit8_ma"].append(1 if r["technique"] in ung_vien[:8] else 0)
            kq[t]["hit8_cha"].append(1 if r["technique_parent"] in cha[:8] else 0)
            if phu["tactic_da_chon"]:
                trung = set(r["tactic_hop_le"].split(";")) & set(phu["tactic_da_chon"])
                kq[t]["tactic_dung"].append(1 if trung else 0)

    n = len(dong)
    if in_ra:
        print("\nSo cau hinh truy xuat, tap %s (n=%d), nguon=%s%s" % (
            split, n, nguon if dung_vector else "bm25",
            ", da tat rerank" if bo_rerank else ", co rerank"))
        print("%-5s %-30s %-30s %s" % ("", "hit@8 ma day du", "hit@8 Technique cha",
                                       "chon dung Tactic"))
        for t in ten_cau_hinh:
            v = kq[t]
            ta = (st.phan_tram(sum(v["tactic_dung"]), len(v["tactic_dung"]))
                  if v["tactic_dung"] else "-")
            print("%-5s %-30s %-30s %s" % (
                t, st.phan_tram(sum(v["hit8_ma"]), n),
                st.phan_tram(sum(v["hit8_cha"]), n), ta))
        print("\nSo theo cap (McNemar chinh xac), hit@8 muc Technique cha:")
        for a, b in (("B", "C"), ("C", "C0")):
            p, nb, nc = st.mcnemar_tu_ket_qua(kq[a]["hit8_cha"], kq[b]["hit8_cha"])
            print("  %s vs %s: %s hon o %d cua so, %s hon o %d, p=%.4f"
                  % (a, b, a, nb, b, nc, p))
    return kq


def thu_rerank(split="dev", nguon="bm25", cac_do_sau=(20, 50, 100),
               truy_van_gon=False, ten_rerank=None, in_ra=True):
    """Do rieng dong gop cua Cross-encoder tren cau hinh PHANG.

    Day la phep so sach nhat cho cau hoi "Cross-encoder co ich khong": giu moi
    thu khac co dinh, chi bat/tat khau xep hang lai, va so theo cap tren cung
    thu tu cua so.

        python -c "from src.measure import retrieval as r; r.thu_rerank()"

    Can sentence-transformers. Lan dau se tai mo hinh ms-marco-TinyBERT (~17 MB).
    """
    import csv
    import io as _io
    import time

    from .. import config, paths
    from ..normalize import evtx
    from ..retrieve import vector as vt
    from ..retrieve.hybrid import TruyXuat
    from . import stats as st

    co_vector = nguon != "bm25"
    tx = TruyXuat(dung_vector=co_vector, in_ra=in_ra, ngoai_tuyen=co_vector)
    dem = vt.nap_dem_cua_so() if co_vector else {}

    with _io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        dong = [r for r in csv.DictReader(f) if r["split"] == split]
    van_ban = [evtx.chuan_hoa(paths.tep_cua_so(r)) for r in dong]
    # Cross-encoder chi doc duoc ~512 token. Ban gon dua phan nhieu thong tin
    # nhat vao khuc dau thay vi dong tieu de khuon mau.
    van_ban_rr = ([evtx.chuan_hoa_gon(paths.tep_cua_so(r)) for r in dong]
                  if truy_van_gon else van_ban)
    n = len(dong)

    def chay(rerank, do_sau):
        c, _ = config.doc(paths.CONFIGS / "B.yaml")
        c["retrieval"]["rerank"] = rerank
        c["retrieval"]["rerank_depth"] = do_sau
        c["retrieval"]["top_techniques"] = 20
        hit = []
        t0 = time.time()
        for r, vb, vr in zip(dong, van_ban, van_ban_rr):
            uv, _p = tx.truy_xuat(vb, c, q_vec=dem.get(r["window_id"]), nguon=nguon,
                                  truy_van_rerank=vr, ten_rerank=ten_rerank)
            cha = []
            for m in uv:
                x = m.split(".")[0]
                if x not in cha:
                    cha.append(x)
            hit.append(1 if r["technique_parent"] in cha[:8] else 0)
        return hit, time.time() - t0

    goc, t_goc = chay(False, 0)
    if in_ra:
        print("\nCross-encoder tren cau hinh PHANG, nguon=%s, tap %s (n=%d)%s"
              % (nguon, split, n, (", truy van GON" if truy_van_gon else "")
                 + (", mo hinh %s" % ten_rerank if ten_rerank else "")))
        print("hit@8 muc Technique cha\n")
        print("%-16s %-30s %10s" % ("", "hit@8 cha", "giay"))
        print("%-16s %-30s %10.1f" % ("khong rerank", st.phan_tram(sum(goc), n), t_goc))

    ra = {"khong_rerank": goc}
    for d in cac_do_sau:
        h, t = chay(True, d)
        ra["rerank_%d" % d] = h
        if in_ra:
            print("%-16s %-30s %10.1f" % ("rerank top-%d" % d, st.phan_tram(sum(h), n), t))

    if in_ra:
        print("\nSo theo cap voi 'khong rerank' (McNemar chinh xac):")
        for d in cac_do_sau:
            p, nb, nc = st.mcnemar_tu_ket_qua(ra["rerank_%d" % d], goc)
            print("  rerank top-%-4d: rerank hon o %2d cua so, kem o %2d, p=%.4f"
                  % (d, nb, nc, p))
        print("\nNhac lai tran da do: 24/37 cua so truot co nhan dung o hang 9-31,")
        print("nen neu Cross-encoder keo duoc het thi hit@8 len toi 84,0%.")
    return ra
