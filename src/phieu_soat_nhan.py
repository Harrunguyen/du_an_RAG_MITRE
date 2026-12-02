# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Dựng phiếu soát nhãn mù cho các cửa sổ bị trả lời sai
    2. Giấu nhãn vàng và dự đoán của hệ thống khỏi người soát
    3. Lưu đáp án riêng để đối chiếu sau khi soát xong

Ghi chú:
    Phieu soat nhan MU: nhan vang hay du doan cua he thong bam bang chung hon.

        python -m src.phieu_soat_nhan --tao
        python -m src.phieu_soat_nhan --doc

    == Viec nay KHONG cai thien do chinh xac ==

    No khong dong gi toi he thong. No cho biet con so 29,19% nen duoc DOC nhu the
    nao. Va tuyet doi KHONG duoc dung ket qua soat de sua nhan vang roi cham lai:
    sua nhan sau khi da thay ket qua la thao tung, lam hong ca phep danh gia. Ket
    qua soat chi duoc bao cao nhu mot phan tich rieng, ghi ro la phan tich hau kiem.

    == Vi sao MU ==

    Neu biet dau la nhan cua bo du lieu, nguoi soat se nghieng ve no — "bo du lieu
    chac dung hon minh". Nen phieu chi hien HAI lua chon, thu tu xao ngau nhien, va
    khong noi cai nao tu dau. Dap an luu rieng o mot tep KHONG duoc mo truoc khi
    soat xong. Cach nay lap lai dung chuan ma kich ban tao phieu gan nhan giai doan giua ky da dat ra o
    giai doan truoc.
"""
import argparse
import csv
import glob
import io
import json
import random
import re
import sys

from . import paths
from .kb import build as kb
from .normalize import evtx

SO_CUA_SO = 30
HAT_GIONG = 20261113
TEP_PHIEU = paths.LABELS / "soat_nhan_PHIEU.txt"
TEP_DAP_AN = paths.LABELS / "KHONG_MO_soat_nhan_dap_an.json"
TEP_CSV = paths.LABELS / "soat_nhan.csv"
DAI_LOG = 2200

RE_KHOI = re.compile(r"^## \[(?P<stt>\d+)/\d+\] (?P<wid>evtx-\d+)\s*$", re.M)


def _nguon_ket_qua():
    f = sorted(glob.glob(str(paths.RESULTS / "*-B20-evtx-test-s1.json")))
    if not f:
        raise SystemExit("Chua co ket qua B20 tren tap test.")
    return json.loads(open(f[0], encoding="utf-8").read())


def tao():
    d = _nguon_ket_qua()
    kho = {x["ma"]: x for x in kb.nap()}

    def sai(p):
        return not (p["pred"] and p["gold_parent"][0]
                    in {m.split(".")[0] for m in p["pred"]})

    ung = [p for p in d["predictions"] if sai(p) and p["pred"]]
    rng = random.Random(HAT_GIONG)
    mau = sorted(rng.sample(ung, min(SO_CUA_SO, len(ung))),
                 key=lambda p: p["window_id"])

    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        man = {r["window_id"]: r for r in csv.DictReader(f)}

    dap_an, ra = {}, [
        "PHIEU SOAT NHAN — MU",
        "=" * 70, "",
        "Voi moi cua so: doc log, roi quyet dinh LUA CHON 1 hay LUA CHON 2 bam",
        "bang chung trong log hon. Ban KHONG biet cai nao la nhan cua bo du lieu",
        "va cai nao la may doan — co y nhu vay.",
        "",
        "  PHAN XU : 1 | 2 | ca-hai | khong-cai-nao",
        "  LY DO   : mot cau ngan, dua vao dau hieu nao trong log",
        "  PHUT    : so phut ban mat cho cua so nay",
        "",
        "KHONG mo labels/KHONG_MO_soat_nhan_dap_an.json truoc khi soat xong.",
        "",
        "Dien xong chay:  python -m src.phieu_soat_nhan --doc",
        "", "=" * 70, "",
    ]

    for i, p in enumerate(mau, 1):
        wid = p["window_id"]
        r = man[wid]
        vang = r["technique_parent"]
        doan = p["pred"][0].split(".")[0]
        cap = [("vang", vang), ("doan", doan)]
        rng.shuffle(cap)
        dap_an[wid] = {"1": cap[0][0], "2": cap[1][0],
                       "vang": vang, "doan": p["pred"][0]}

        vb = evtx.tom_tat(evtx.doc_su_kien(paths.tep_cua_so(r)))
        cat = "" if len(vb) <= DAI_LOG else "\n... (ban day du o labels/kappa_cua_so/)"
        ra += [
            "## [%d/%d] %s" % (i, len(mau), wid), "",
            "-" * 70, vb[:DAI_LOG] + cat, "-" * 70, "",
            "  LUA CHON 1 : %s — %s" % (cap[0][1], kho.get(cap[0][1], {}).get("ten", "?")),
            "  LUA CHON 2 : %s — %s" % (cap[1][1], kho.get(cap[1][1], {}).get("ten", "?")),
            "",
            "  PHAN XU :", "  LY DO   :", "  PHUT    :", "", "",
        ]

    TEP_PHIEU.write_text("\n".join(ra), encoding="utf-8")
    TEP_DAP_AN.write_text(json.dumps(dap_an, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    print("Da tao %s  (%d cua so)" % (TEP_PHIEU, len(mau)))
    print("Dap an o %s — DUNG MO truoc khi soat xong." % TEP_DAP_AN)
    print()
    print("Tong so cua so B20 tra loi sai ma co du doan: %d" % len(ung))
    return 0


def doc():
    noi = TEP_PHIEU.read_text(encoding="utf-8")
    dap = json.loads(TEP_DAP_AN.read_text(encoding="utf-8"))
    khoi = list(RE_KHOI.finditer(noi))
    HOP_LE = {"1", "2", "ca-hai", "khong-cai-nao"}

    dong, chua, la = [], [], []
    for i, m in enumerate(khoi):
        wid = m.group("wid")
        phan = noi[m.end():(khoi[i + 1].start() if i + 1 < len(khoi) else len(noi))]
        def lay(ten):
            mm = re.search(r"^\s*%s\s*:(.*)$" % ten, phan, re.M)
            return mm.group(1).strip() if mm else ""
        px, ly, ph = lay("PHAN XU").lower(), lay("LY DO"), lay("PHUT")
        if not px:
            chua.append(wid)
            continue
        if px not in HOP_LE:
            la.append((wid, px))
            continue
        d = dap[wid]
        ket = ("nhan vang dung" if d.get(px) == "vang" else
               "he thong dung hon" if d.get(px) == "doan" else
               "ca hai hop ly" if px == "ca-hai" else "ca hai sai")
        dong.append({"window_id": wid, "nhan_vang": d["vang"], "he_thong": d["doan"],
                     "phan_xu": px, "ket_luan": ket, "ly_do": ly, "so_phut": ph})

    with io.open(TEP_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["window_id", "nhan_vang", "he_thong",
                                          "phan_xu", "ket_luan", "ly_do", "so_phut"])
        w.writeheader()
        w.writerows(dong)

    print("Da ghi %s — %d/%d cua so da soat" % (TEP_CSV, len(dong), len(khoi)))
    if la:
        print("PHAN XU phai la 1 / 2 / ca-hai / khong-cai-nao (%d dong la): %s"
              % (len(la), la[:6]))
    if chua:
        print("Chua soat (%d): %s" % (len(chua), ", ".join(chua[:10])))
    if not dong:
        return 0

    from collections import Counter
    dem = Counter(r["ket_luan"] for r in dong)
    print()
    print("=== KET QUA SOAT ===")
    for k, v in dem.most_common():
        print("  %-20s %2d/%d (%.0f%%)" % (k, v, len(dong), 100 * v / len(dong)))
    nghi = dem["he thong dung hon"] + dem["ca hai hop ly"]
    print()
    print("  %d/%d (%.0f%%) so loi la BAT DONG VE NHAN chu khong phai mo hinh hong."
          % (nghi, len(dong), 100 * nghi / len(dong)))
    print()
    print("  Con so nay la PHAN TICH HAU KIEM. Khong dung no de sua nhan vang")
    print("  roi cham lai — ket qua chinh thuc giu nguyen 29,19% micro.")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m src.phieu_soat_nhan")
    p.add_argument("--tao", action="store_true")
    p.add_argument("--doc", action="store_true")
    a = p.parse_args(argv)
    if a.tao == a.doc:
        p.error("chon dung mot trong --tao hoac --doc")
    return tao() if a.tao else doc()


if __name__ == "__main__":
    sys.exit(main())
