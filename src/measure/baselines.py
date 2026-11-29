# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Đo sáu đường cơ sở tầm thường trên bộ EVTX
    2. Phân biệt năng lực của hệ thống với độ dễ của bộ dữ liệu
    3. Đo riêng đường cơ sở rò rỉ theo tên tệp

Ghi chú:
    Cac moc tam thuong tren bo EVTX (muc 5.1 ke hoach).

    Muc dich: biet mot cach doan ngu ngoc dat bao nhieu, de con so cua he thong co
    cho ma so sanh. Nguong dat cua de tai duoc dinh nghia tu day.

    Hai loai moc, phai doc tach bach:
      - moc HOP LE: chi dung dac trung co that trong log (Event ID, Channel,
        Provider). He thong phai vuot han loai nay moi co y nghia.
      - moc KHONG HOP LE: dung thong tin le ra khong duoc thay (token ten tep, ma
        ATT&CK lo trong noi dung). Chung do do RO RI cua bo du lieu, khong phai do
        do kho cua bai toan. Cao la tin xau.

    Cach do: 1-NN leave-one-out voi do tuong tu Jaccard tren tap dac trung. Bao cao
    ca micro (theo cua so) va macro (trung binh theo Technique). MACRO LA CON SO
    CHINH vi phan bo lop lech.
"""
import collections
import csv
import io
import re
import statistics as st
import xml.etree.ElementTree as ET

from .. import paths
from ..normalize import evtx

RE_MA_ATTCK = re.compile(r"\bT\d{4}(?:\.\d{3})?\b")
RE_TOKEN = re.compile(r"[A-Za-z]{3,}|\d{3,}")


def _jaccard(a, b):
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def loo_1nn(khoa, nhan):
    """1-NN leave-one-out. Tra ve (micro, macro)."""
    dung = []
    for i in range(len(khoa)):
        tot, diem = None, -1.0
        for j in range(len(khoa)):
            if i == j:
                continue
            d = _jaccard(khoa[i], khoa[j])
            if d > diem:
                diem, tot = d, nhan[j]
        dung.append(1 if tot == nhan[i] else 0)
    micro = sum(dung) / len(dung)
    theo_lop = collections.defaultdict(list)
    for d, n in zip(dung, nhan):
        theo_lop[n].append(d)
    macro = st.mean(st.mean(v) for v in theo_lop.values())
    return micro, macro


def moc_hang_so(nhan):
    """Luon doan Technique pho bien nhat."""
    pho_bien = collections.Counter(nhan).most_common(1)[0][0]
    dung = [1 if n == pho_bien else 0 for n in nhan]
    theo_lop = collections.defaultdict(list)
    for d, n in zip(dung, nhan):
        theo_lop[n].append(d)
    return sum(dung) / len(dung), st.mean(st.mean(v) for v in theo_lop.values())


def ma_attck_tho(duong_dan):
    """Cac ma ATT&CK lo trong NOI DUNG log, doc trước khi loc.

    Chi dung de DO muc ro ri (muc 5.5), khong bao gio dung lam dau vao.
    """
    from Evtx.Evtx import Evtx
    ra = set()
    with Evtx(str(duong_dan)) as log:
        for rec in log.records():
            try:
                x = rec.xml()
            except Exception:
                continue
            ra.update(m.group(0).upper() for m in RE_MA_ATTCK.finditer(x))
    return ra


DEM = paths.DATA / "kb" / "dac_trung_evtx.json"


def doc_dac_trung(gioi_han=None, dung_dem=True):
    """Doc manifest va rut dac trung cho moi cua so.

    Rut dac trung phai doc 266 tep .evtx, mat khoang hai phut, nen ket qua duoc
    dem vao data/kb/. Dem tu dong bo khi manifest doi (so sanh theo sha256 cua
    cot window_id + technique + split).
    """
    import hashlib
    import json

    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        _dong = list(csv.DictReader(f))
    van = "\n".join("%s|%s|%s" % (r["window_id"], r["technique"], r["split"])
                    for r in _dong)
    khoa = hashlib.sha256(van.encode()).hexdigest()

    if dung_dem and not gioi_han and DEM.exists():
        d = json.loads(DEM.read_text(encoding="utf-8"))
        if d.get("khoa") == khoa:
            for m in d["muc"]:
                for k in ("event_id", "channel", "provider", "token_ten_tep", "ma_lo"):
                    m[k] = frozenset(m[k])
            return d["muc"]

    ra = _rut_dac_trung(gioi_han)
    if not gioi_han:
        DEM.parent.mkdir(parents=True, exist_ok=True)
        DEM.write_text(json.dumps({"khoa": khoa, "muc": [
            {k: (sorted(v) if isinstance(v, (set, frozenset)) else v) for k, v in m.items()}
            for m in ra]}, ensure_ascii=False), encoding="utf-8")
    return ra


def _rut_dac_trung(gioi_han=None):
    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        dong = list(csv.DictReader(f))
    if gioi_han:
        dong = dong[:gioi_han]
    ra = []
    for r in dong:
        tep = paths.tep_cua_so(r)
        # KHONG gioi han so su kien o day. Muc 60 trong khau chuan hoa la de
        # vua cua so ngu canh cua mo hinh; moc tam thuong thi do THUOC TINH CUA
        # DU LIEU nen phai thay het. 18/266 cua so (6,8%) co hon 60 su kien.
        sk = evtx.doc_su_kien(tep, gioi_han=10 ** 9)
        ra.append({
            "window_id": r["window_id"],
            "nhan": r["technique"],
            "nhan_cha": r["technique_parent"],
            "event_id": frozenset(s["event_id"] for s in sk if s["event_id"]),
            "channel": frozenset(s["channel"] for s in sk if s["channel"]),
            "provider": frozenset(s["provider"] for s in sk if s["provider"]),
            "token_ten_tep": frozenset(
                t.lower() for t in RE_TOKEN.findall(tep.stem)),
            "ma_lo": ma_attck_tho(tep),
        })
    return ra


def moc_doc_ma_lo(dac_trung):
    """Moc 'doc trom': neu noi dung log co ma ATT&CK thi doan luon ma do.

    Khong phai 1-NN. Bao cao do phu (bao nhieu cua so doan duoc) va do chinh xac
    tren phan doan duoc.
    """
    phu, dung = 0, 0
    for d in dac_trung:
        if not d["ma_lo"]:
            continue
        phu += 1
        cha = {m.split(".")[0] for m in d["ma_lo"]}
        if d["nhan"] in d["ma_lo"] or d["nhan"] in cha:
            dung += 1
    n = len(dac_trung)
    return {"so_cua_so_co_ma": phu, "ti_le_phu": phu / n,
            "doan_dung": dung, "do_chinh_xac_tren_phan_phu": (dung / phu) if phu else 0.0,
            "dong_gop_micro": dung / n}


def chay(gioi_han=None, in_ra=True, muc="ma"):
    """muc='ma' cham o ma day du, muc='cha' cham o Technique cha.

    Chot ngay 11/11/2026: bao cao ca hai, lay muc cha lam so chinh, vi 44 nhan
    wildcard von da bi quy ve cha nen tap nhan pha hai muc.
    """
    dt = doc_dac_trung(gioi_han)
    nhan = [d["nhan_cha" if muc == "cha" else "nhan"] for d in dt]
    kq = {}
    kq["B0 hang so (hop le)"] = moc_hang_so(nhan)
    kq["B1 tap Event ID (hop le)"] = loo_1nn([d["event_id"] for d in dt], nhan)
    kq["B2 Channel (hop le)"] = loo_1nn([d["channel"] for d in dt], nhan)
    kq["B3 Provider (hop le)"] = loo_1nn([d["provider"] for d in dt], nhan)
    kq["B4 EventID + Provider (hop le)"] = loo_1nn(
        [d["event_id"] | d["provider"] for d in dt], nhan)
    kq["B5 token ten tep (KHONG hop le)"] = loo_1nn(
        [d["token_ten_tep"] for d in dt], nhan)
    ma = moc_doc_ma_lo(dt)

    if in_ra:
        print("=== Cham o muc %s ===" % ("Technique cha" if muc == "cha" else "ma day du"))
        print("So cua so: %d, so lop: %d" % (len(dt), len(set(nhan))))
        print("%-34s %8s %8s" % ("moc", "micro", "macro"))
        for k, (mi, ma_) in kq.items():
            print("%-34s %7.1f%% %7.1f%%" % (k, 100 * mi, 100 * ma_))
        tot = max(v[1] for k, v in kq.items() if "KHONG" not in k)
        print()
        print("Moc hop le manh nhat: %.1f%% macro -> nguong dat = %.1f%% macro"
              % (100 * tot, 100 * tot + 10))
        print()
        print("B6 doc ma ATT&CK lo trong noi dung (KHONG hop le):")
        print("   phu %d/%d cua so (%.1f%%), doan dung %d, chinh xac tren phan phu %.1f%%"
              % (ma["so_cua_so_co_ma"], len(dt), 100 * ma["ti_le_phu"],
                 ma["doan_dung"], 100 * ma["do_chinh_xac_tren_phan_phu"]))
    return kq, ma


if __name__ == "__main__":
    for _muc in ("ma", "cha"):
        chay(muc=_muc)
        print()
