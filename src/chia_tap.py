# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Chia 266 cửa sổ thành tập phát triển và tập kiểm tra
    2. Phân tầng theo Technique để mọi lớp đều có mặt trong tập kiểm tra
    3. Ghi mã băm sha256 của tập kiểm tra để khoá lại

Ghi chú:
    Chia lai tap dev/test cua bo EVTX, phan tang theo Technique.

    Chay mot lan, ngay 11/11/2026, TRUOC khi mo tap test lan nao. Ly do: tap dev cu
    chi co 31 cua so nen khoang tin cay rong toi +-17 diem, khong du de chinh sieu
    tham so.

    Hai rang buoc:
      - moi Technique phai con it nhat MOT cua so trong tap test, vi macro la trung
        binh theo Technique; Technique nao khong co mau test thi khong tinh duoc.
      - seed co dinh, de chay lai ra dung tap do.

        python -m src.chia_tap --xem       # chi xem truoc, khong ghi
        python -m src.chia_tap --ghi       # ghi that
"""
import argparse
import collections
import csv
import hashlib
import io
import random
import sys

from . import paths

SEED = 20261111
TI_LE_DEV = 0.30


def chia(dong, ti_le=TI_LE_DEV, seed=SEED):
    rng = random.Random(seed)
    theo_lop = collections.defaultdict(list)
    for r in dong:
        theo_lop[r["technique"]].append(r["window_id"])
    dev = set()
    for ma in sorted(theo_lop):
        ids = sorted(theo_lop[ma])
        rng.shuffle(ids)
        # lam tron, nhung luon chua it nhat mot mau lai cho tap test
        lay = min(int(round(len(ids) * ti_le)), len(ids) - 1)
        dev.update(ids[:lay])
    return dev


def sha_tap_test(dong):
    ids = sorted(r["window_id"] for r in dong if r["split"] == "test")
    return hashlib.sha256("\n".join(ids).encode()).hexdigest(), len(ids)


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m src.chia_tap")
    p.add_argument("--ghi", action="store_true", help="ghi that; mac dinh chi xem truoc")
    p.add_argument("--ti-le", type=float, default=TI_LE_DEV)
    a = p.parse_args(argv)

    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        cot = csv.DictReader(f)
        dong = list(cot)
        ten_cot = cot.fieldnames

    cu_sha, cu_n = sha_tap_test(dong)
    cu_dev = sum(1 for r in dong if r["split"] == "dev")

    dev = chia(dong, a.ti_le)
    for r in dong:
        r["split"] = "dev" if r["window_id"] in dev else "test"
    moi_sha, moi_n = sha_tap_test(dong)

    lop_test = {r["technique"] for r in dong if r["split"] == "test"}
    lop_dev = {r["technique"] for r in dong if r["split"] == "dev"}
    tat_ca = {r["technique"] for r in dong}

    print("Truoc: dev %d / test %d, sha %s" % (cu_dev, cu_n, cu_sha[:16]))
    print("Sau  : dev %d / test %d, sha %s" % (len(dev), moi_n, moi_sha[:16]))
    print("Technique: tong %d, co mat trong test %d, co mat trong dev %d"
          % (len(tat_ca), len(lop_test), len(lop_dev)))
    thieu = tat_ca - lop_test
    if thieu:
        print("LOI: Technique khong co mau test: %s" % sorted(thieu))
        return 1
    print("Moi Technique deu con mau trong test: dat")

    if not a.ghi:
        print("\n(chi xem truoc. Them --ghi de ghi that)")
        return 0

    with io.open(paths.MANIFEST_EVTX, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ten_cot)
        w.writeheader()
        w.writerows(dong)
    paths.TEST_SET_SHA256.write_text(moi_sha + "\n", encoding="utf-8")
    print("\nDa ghi manifest va sha256 moi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
