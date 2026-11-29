# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Tạo phiếu gán nhãn cho phép đo đồng thuận nội bộ
    2. Xáo thứ tự dòng giữa hai lượt gán

Ghi chú:
    Tao phieu gan nhan cho phep do dong thuan noi bo (muc 3.3).

        python -m src.tao_phieu_kappa --luot 1
        python -m src.tao_phieu_kappa --luot 2      # sau sau tuan

    MAU GIU NGUYEN giua hai luot (cung 50 cua so, cung hat giong), chi THU TU la
    khac, de luot 2 khong nho theo vi tri.

    == Vi sao KHONG co de xuat cua AI ==

    Muc 3.1 mo ta Tang 2 la "AI de xuat, nguoi tham dinh". Neu cai AI do chinh la
    he thong dang duoc danh gia thi nhan vang bi nhiem: no se nghieng ve dung
    nhung gi he thong sinh ra, va con so cuoi cung bi thoi len. Khong sua duoc o
    khau phan tich.

    Nen phieu nay gop mau kappa voi tap chung thuc khong-AI cua Tang 3: gan thu
    cong hoan toan. Phuc vu ca hai muc dich, tranh han nhiem, va it viec hon lam
    rieng hai bo.

    == Nhung gi NGUOI GAN NHAN duoc thay, va khong duoc thay ==

    Duoc thay: van ban cua so DA LOC (khong con ma ATT&CK lo trong noi dung), va
    nhan Tang 1 lay tu ten thu muc — day la su that co san, khong phai de xuat cua
    may.

    KHONG duoc thay: duong dan va ten tep. Moc tam thuong B5 dat 31,2% macro chi
    bang cach doc ten tep (muc 5.1), nen de lo ten tep la bien viec gan nhan thanh
    tra chuoi.
"""
import argparse
import csv
import io
import random
import sys

from . import paths
from .normalize import evtx

SO_CUA_SO = 50
HAT_GIONG_MAU = 20261112          # chon mau — GIU NGUYEN o ca hai luot
HAT_GIONG_THU_TU = {1: 101, 2: 202}   # xao thu tu — KHAC nhau giua hai luot

THU_MUC_VAN_BAN = paths.LABELS / "kappa_cua_so"
TEP_MAU = paths.LABELS / "kappa_mau_50.csv"

COT = ["stt", "window_id", "so_su_kien", "kenh", "event_id", "nhan_tang1",
       "technique_bo_sung", "do_chac", "ghi_chu", "so_phut"]


def chon_mau():
    """50 cua so, cung mot tap o ca hai luot."""
    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        dong = list(csv.DictReader(f))
    rng = random.Random(HAT_GIONG_MAU)
    return sorted(rng.sample(dong, SO_CUA_SO), key=lambda r: r["window_id"])


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m src.tao_phieu_kappa")
    p.add_argument("--luot", type=int, choices=[1, 2], required=True)
    a = p.parse_args(argv)

    mau = chon_mau()
    TEP_MAU.write_text(
        "window_id\n" + "\n".join(r["window_id"] for r in mau) + "\n",
        encoding="utf-8")

    THU_MUC_VAN_BAN.mkdir(parents=True, exist_ok=True)
    for r in mau:
        dich = THU_MUC_VAN_BAN / ("%s.txt" % r["window_id"])
        if not dich.exists():
            sk = evtx.doc_su_kien(paths.tep_cua_so(r))
            dich.write_text(evtx.tom_tat(sk), encoding="utf-8")

    thu_tu = list(mau)
    random.Random(HAT_GIONG_THU_TU[a.luot]).shuffle(thu_tu)

    dich = paths.LABELS / ("kappa_luot%d.csv" % a.luot)
    if dich.exists():
        raise SystemExit(
            "Da co %s. Khong ghi de — neu ghi de la mat luot gan nhan cu." % dich)
    with io.open(dich, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COT)
        w.writeheader()
        for i, r in enumerate(thu_tu, 1):
            sk_text = (THU_MUC_VAN_BAN / ("%s.txt" % r["window_id"])).read_text(
                encoding="utf-8")
            dau = sk_text.splitlines()
            def lay(tien_to):
                for d in dau[:6]:
                    if d.startswith(tien_to):
                        return d.split(":", 1)[1].strip()[:60]
                return ""
            w.writerow({
                "stt": i,
                "window_id": r["window_id"],
                "so_su_kien": r["n_events"],
                "kenh": lay("Kenh"),
                "event_id": lay("Event ID"),
                "nhan_tang1": "%s (%s)" % (r["technique"], r["technique_name"]),
                "technique_bo_sung": "",
                "do_chac": "",
                "ghi_chu": "",
                "so_phut": "",
            })

    print("Da tao %s" % dich)
    print("Van ban %d cua so o %s" % (len(mau), THU_MUC_VAN_BAN))
    print("Danh sach mau co dinh o %s" % TEP_MAU)
    print()
    print("Mo tep csv bang Excel, doc van ban tung cua so trong thu muc tren,")
    print("va dien ba cot: technique_bo_sung, do_chac, ghi_chu.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
