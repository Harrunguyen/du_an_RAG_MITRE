# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Gộp phiếu gán nhãn thành một tệp duy nhất để điền
    2. Đọc ngược tệp đã điền thành bảng kết quả

Ghi chú:
    Gop phieu gan nhan thanh MOT tep de dien, roi doc nguoc lai thanh CSV.

        python -m src.phieu_kappa_mot_tep --luot 1 --tao     # tao tep de dien
        python -m src.phieu_kappa_mot_tep --luot 1 --doc     # doc nguoc vao CSV

    Ly do ton tai: mo CSV trong Excel roi lat qua lat lai 50 tep van ban o thu muc
    khac la cach lam kho so, va de dien nham dong. Tep nay dat van ban cua so ngay
    tren o can dien.
"""
import argparse
import csv
import io
import re
import sys

from . import paths

DAI_VAN_BAN = 2500
RE_KHOI = re.compile(
    r"^## \[(?P<stt>\d+)/50\] (?P<wid>evtx-\d+)\s*$", re.M)


def tep_phieu(luot):
    return paths.LABELS / ("kappa_luot%d_PHIEU.txt" % luot)


def tep_csv(luot):
    return paths.LABELS / ("kappa_luot%d.csv" % luot)


def tao(luot):
    with io.open(tep_csv(luot), encoding="utf-8-sig") as f:
        dong = list(csv.DictReader(f))

    ra = [
        "PHIEU GAN NHAN - LUOT %d" % luot,
        "=" * 70,
        "",
        "Doc labels/kappa_huong_dan.md truoc khi bat dau.",
        "",
        "Cach dien: moi cua so co mot khoi 4 dong o cuoi. Dien vao sau dau hai",
        "cham, KHONG xoa ten truong, KHONG doi thu tu cac khoi.",
        "",
        "  BO SUNG : ma ATT&CK bo sung, cach nhau bang dau ;   hoac  khong",
        "  CHAC    : cao | vua | thap",
        "  GHI CHU : mot cau ngan, dua vao dau hieu nao",
        "  PHUT    : so phut ban mat cho cua so nay",
        "",
        "Dien xong, luu tep roi chay:",
        "    python -m src.phieu_kappa_mot_tep --luot %d --doc" % luot,
        "",
        "=" * 70,
        "",
    ]

    for r in dong:
        wid = r["window_id"]
        vb = (paths.LABELS / "kappa_cua_so" / ("%s.txt" % wid)).read_text(
            encoding="utf-8")
        cat = ""
        if len(vb) > DAI_VAN_BAN:
            vb = vb[:DAI_VAN_BAN]
            cat = ("\n... (cat bot; ban day du o labels/kappa_cua_so/%s.txt)" % wid)
        ra += [
            "## [%s/50] %s" % (r["stt"], wid),
            "",
            "Nhan Tang 1 da cho: %s" % r["nhan_tang1"],
            "",
            "-" * 70,
            vb + cat,
            "-" * 70,
            "",
            "  BO SUNG :",
            "  CHAC    :",
            "  GHI CHU :",
            "  PHUT    :",
            "",
            "",
        ]

    tep_phieu(luot).write_text("\n".join(ra), encoding="utf-8")
    print("Da tao %s" % tep_phieu(luot))
    print("Mo bang Notepad hoac VS Code, dien xong thi chay lai voi --doc")
    return 0


def doc(luot):
    noi_dung = tep_phieu(luot).read_text(encoding="utf-8")
    khoi = list(RE_KHOI.finditer(noi_dung))
    if not khoi:
        raise SystemExit("Khong tim thay khoi nao trong %s" % tep_phieu(luot))

    gia_tri = {}
    for i, m in enumerate(khoi):
        dau = m.end()
        cuoi = khoi[i + 1].start() if i + 1 < len(khoi) else len(noi_dung)
        phan = noi_dung[dau:cuoi]
        d = {}
        for ten, khoa in (("BO SUNG", "technique_bo_sung"), ("CHAC", "do_chac"),
                          ("GHI CHU", "ghi_chu"), ("PHUT", "so_phut")):
            mm = re.search(r"^\s*%s\s*:(.*)$" % ten, phan, re.M)
            d[khoa] = mm.group(1).strip() if mm else ""
        gia_tri[m.group("wid")] = d

    with io.open(tep_csv(luot), encoding="utf-8-sig") as f:
        cot = csv.DictReader(f)
        dong = list(cot)
        ten_cot = cot.fieldnames

    from . import attack
    idx = attack.nap()["tech"]
    RE_MA = re.compile(r"^T\d{4}(?:\.\d{3})?$")
    CHAC = {"cao", "vua", "thap", ""}

    chua_dien, ma_la, chac_la, trung_tang1 = [], [], [], []
    for r in dong:
        d = gia_tri.get(r["window_id"])
        if d:
            r.update(d)
        gt = r["technique_bo_sung"].strip()
        if not gt:
            chua_dien.append(r["window_id"])
            continue
        if r["do_chac"].strip().lower() not in CHAC:
            chac_la.append((r["window_id"], r["do_chac"]))
        if gt.lower() in ("khong", "không", "none", "-"):
            continue
        cha_tang1 = r["nhan_tang1"].split(" ")[0]
        for m in [x.strip().upper() for x in gt.replace(",", ";").split(";") if x.strip()]:
            if not RE_MA.match(m):
                ma_la.append((r["window_id"], m, "sai dinh dang"))
            elif m not in idx:
                ma_la.append((r["window_id"], m, "khong co trong ATT&CK 20.1"))
            elif idx[m]["revoked"]:
                ma_la.append((r["window_id"], m, "da revoked"))
            elif idx[m]["deprecated"]:
                ma_la.append((r["window_id"], m, "da deprecated"))
            if m == cha_tang1:
                trung_tang1.append((r["window_id"], m))

    with io.open(tep_csv(luot), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ten_cot)
        w.writeheader()
        w.writerows(dong)

    print("Da cap nhat %s" % tep_csv(luot))
    print("Da dien: %d/%d cua so" % (len(dong) - len(chua_dien), len(dong)))
    if chua_dien:
        print("Chua dien (%d): %s" % (len(chua_dien), ", ".join(chua_dien[:12])))
        if len(chua_dien) > 12:
            print("   ... va %d cua so nua" % (len(chua_dien) - 12))
    else:
        print("Day du.")

    if ma_la:
        print()
        print("MA CO VAN DE (%d) — sua trong tep PHIEU roi chay lai:" % len(ma_la))
        for w, m, ly in ma_la[:15]:
            print("   %-12s %-12s %s" % (w, m, ly))
    if chac_la:
        print()
        print("Cot do_chac phai la cao/vua/thap (%d dong la):" % len(chac_la))
        for w, v in chac_la[:10]:
            print("   %-12s %r" % (w, v))
    if trung_tang1:
        print()
        print("Lap lai nhan Tang 1 (%d dong) — bo sung nghia la NGOAI nhan da cho:"
              % len(trung_tang1))
        for w, m in trung_tang1[:10]:
            print("   %-12s %s" % (w, m))
    if not (ma_la or chac_la or trung_tang1) and not chua_dien:
        print("Khong thay van de nao. Giu nguyen tep nay, sau tuan nua lam luot 2.")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m src.phieu_kappa_mot_tep")
    p.add_argument("--luot", type=int, choices=[1, 2], required=True)
    p.add_argument("--tao", action="store_true")
    p.add_argument("--doc", action="store_true")
    a = p.parse_args(argv)
    if a.tao == a.doc:
        p.error("chon dung mot trong --tao hoac --doc")
    return tao(a.luot) if a.tao else doc(a.luot)


if __name__ == "__main__":
    sys.exit(main())
