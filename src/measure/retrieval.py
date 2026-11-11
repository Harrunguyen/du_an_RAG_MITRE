"""Do khau truy xuat, tach roi khoi khau sinh (muc 7.2, tuan 5).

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
