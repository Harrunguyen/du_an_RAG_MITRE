# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Thử các cách đánh trọng số cho từng phần của đoạn tri thức
    2. Đo tác động lên hit@8 và hit@20 ở mức Technique cha
    3. So từng biến thể với bản gốc bằng McNemar

Ghi chú:
    Do thu: danh trong so khac nhau cho tung phan cua doan tri thuc ATT&CK.

    Ly do: doan tri thuc hien la MOT tui tu phang. Hon 1.000 ky tu van xuoi khai
    quat cua ATT&CK dang pha loang 400-1.500 ky tu tu vung log nam trong phan
    "Phat hien". Ngoai ra dong "Nen tang" liet ke gan nhu y het nhau giua cac
    Technique va chua dung tu "windows" - mot trong bon tu hut truy van da ghi
    nhan truoc day (event, security, microsoft, windows).

    Phep do nay KHONG goi LLM. Chi BM25, nen chay het vai giay.

        python -m src.measure.trong_so

    KY LUAT: chi do tren tap dev. Day la y tuong nghi ra SAU khi da mo Cong 2.
"""
import csv
import io
import sys

from .. import paths
from ..kb import build as kb
from ..normalize import evtx as nz
from ..retrieve.bm25 import BM25
from . import stats

MOC_MO_TA = "\nMo ta: "


def _tach(d):
    """Tra ve (dau, mo_ta, phat_hien). 'dau' gom ma, ten, Tactic, nen tang, nguon."""
    v = d["van_ban"]
    i = v.find(MOC_MO_TA)
    dau = v[:i] if i >= 0 else v
    return dau, (d.get("mo_ta") or ""), (d.get("phat_hien") or "")


def _bo_dong(dau, tien_to):
    return "\n".join(x for x in dau.split("\n") if not x.startswith(tien_to))


def cac_bien_the(kho):
    tach = [_tach(d) for d in kho]
    bt = {}
    bt["G0 nguyen trang"] = [
        "%s\nMo ta: %s\nPhat hien: %s" % (a, b, c) for a, b, c in tach]
    bt["G1 Phat hien x2"] = [
        "%s\nMo ta: %s\nPhat hien: %s\n%s" % (a, b, c, c) for a, b, c in tach]
    bt["G2 Phat hien x3"] = [
        "%s\nMo ta: %s\nPhat hien: %s\n%s\n%s" % (a, b, c, c, c) for a, b, c in tach]
    bt["G3 cat Mo ta 400"] = [
        "%s\nMo ta: %s\nPhat hien: %s" % (a, b[:400], c) for a, b, c in tach]
    bt["G4 bo han Mo ta"] = [
        "%s\nPhat hien: %s" % (a, c) for a, b, c in tach]
    bt["G5 bo dong Nen tang"] = [
        "%s\nMo ta: %s\nPhat hien: %s" % (_bo_dong(a, "Nen tang:"), b, c)
        for a, b, c in tach]
    bt["G6 bo Nen tang + PHx2"] = [
        "%s\nMo ta: %s\nPhat hien: %s\n%s" % (_bo_dong(a, "Nen tang:"), b, c, c)
        for a, b, c in tach]
    bt["G7 bo Nen tang, cat Mo ta, PHx2"] = [
        "%s\nMo ta: %s\nPhat hien: %s\n%s"
        % (_bo_dong(a, "Nen tang:"), b[:400], c, c) for a, b, c in tach]
    return bt


def nap_dev():
    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        dong = [r for r in csv.DictReader(f) if r["split"] == "dev"]
    ra = []
    for r in dong:
        van_ban = nz.tom_tat(nz.doc_su_kien(paths.tep_cua_so(r)))
        ra.append((r["window_id"], van_ban, r["technique_parent"]))
    return ra


def trung(kho, thu_tu, nhan_cha, k):
    return any(kho[i]["ma"].split(".")[0] == nhan_cha for i, _d in thu_tu[:k])


def chay(cac_k=(8, 20)):
    kho = kb.nap()
    print("Nap %d doan tri thuc" % len(kho))
    dev = nap_dev()
    print("Nap %d cua so tap phat trien\n" % len(dev))

    bt = cac_bien_the(kho)
    kq = {}
    for ten, tai_lieu in bt.items():
        bm = BM25(tai_lieu)
        t = {k: [] for k in cac_k}
        for _w, van_ban, nc in dev:
            th = bm.xep_hang(van_ban, k=max(cac_k))
            for k in cac_k:
                t[k].append(1 if trung(kho, th, nc, k) else 0)
        kq[ten] = t
        print("  da do %s" % ten)

    n = len(dev)
    goc = kq["G0 nguyen trang"]
    print()
    print("%-34s %-16s %-16s %s" % ("bien the", "hit@8 cha", "hit@20 cha",
                                    "McNemar hit@8 so voi G0"))
    print("-" * 100)
    for ten, t in kq.items():
        d8 = 100.0 * sum(t[8]) / n
        d20 = 100.0 * sum(t[20]) / n
        if ten.startswith("G0"):
            so = "-"
        else:
            p, b, c = stats.mcnemar_tu_ket_qua(t[8], goc[8])
            so = "hon %d / kem %d, p = %.4f%s" % (b, c, p, "  **" if p < 0.05 else "")
        print("%-34s %-16s %-16s %s"
              % (ten, "%.1f%% (%d/%d)" % (d8, sum(t[8]), n),
                 "%.1f%% (%d/%d)" % (d20, sum(t[20]), n), so))
    print()
    print("** = co y nghia thong ke (p < 0,05)")
    print("Chi do tren tap dev. Bien the nao thang van la cau hinh hau nghiem.")
    return 0


if __name__ == "__main__":
    sys.exit(chay())
