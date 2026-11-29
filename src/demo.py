# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Chạy một cửa sổ qua trọn chuỗi xử lý và in ra từng bước
    2. Phát lại vết đã lưu để demo không phải chờ mô hình
    3. Cho phép dán nhật ký bất kỳ từ dòng lệnh

Ghi chú:
    Demo phat lai vet: chay mot cua so qua tron pipeline va in tung buoc.

        python -m src.demo evtx-0007              # mot cua so trong bo danh gia
        python -m src.demo evtx-0007 --so-sanh    # chay CA A va B20 canh nhau
        python -m src.demo --liet-ke              # xem co nhung cua so nao
        python -m src.demo --tep "C:\tmp\abc.evtx"   # mot tep .evtx bat ky
        python -m src.demo --dan                  # dan van ban log tu ban phim
        python -m src.demo --bat-may 10           # bat log Security 10 phut gan nhat

    Khong phai mo phong: moi con so in ra deu do chinh pipeline sinh ra tai cho.

    Che do --so-sanh la phan dang trinh bay nhat: cung mot cua so log, tat RAG thi
    mo hinh tra loi theo tri nho, bat RAG thi no chi ra Technique kem dong log lam
    bang chung.
"""
import argparse
import csv
import io
import pathlib
import sys
import time

from . import config, paths
from .generate import ground, llm, prompt
from .kb import build as kb
from .normalize import evtx
from .retrieve.hybrid import TruyXuat

NGAN = 60


def _vach(ten):
    print("\n" + "=" * 74)
    print("  " + ten)
    print("=" * 74)


def bat_log_may(so_phut, kenh="Security"):
    """Xuat log <so_phut> phut gan nhat cua may nay ra mot tep .evtx tam.

    Chi chay duoc tren Windows va can quyen quan tri cho kenh Security.
    CHUA KIEM THU — viet de demo, neu hong thi dung lenh wevtutil truc tiep.
    """
    import subprocess
    import tempfile

    dich = pathlib.Path(tempfile.gettempdir()) / ("bat_%d_phut.evtx" % so_phut)
    if dich.exists():
        dich.unlink()
    truy_van = ("*[System[TimeCreated[timediff(@SystemTime) <= %d]]]"
                % (so_phut * 60 * 1000))
    lenh = ["wevtutil", "epl", kenh, str(dich), "/q:" + truy_van]
    print("  chay: %s" % " ".join(lenh))
    ra = subprocess.run(lenh, capture_output=True, text=True)
    if ra.returncode != 0:
        raise SystemExit(
            "wevtutil bao loi: %s\n"
            "Kenh Security can PowerShell chay voi quyen quan tri.\n"
            "Thu kenh khac: --bat-may %d --kenh Application"
            % (ra.stderr.strip()[:300], so_phut))
    return dich


def _doc_dong(wid):
    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["window_id"] == wid:
                return r
    raise SystemExit("Khong co cua so %s trong manifest" % wid)


def chay_tu_do(van_ban, ten_cau_hinh, tx, kho_theo_ma):
    """Chay pipeline tren van ban log bat ky, khong co nhan de doi chieu."""
    cfg, _h = config.doc(paths.CONFIGS / ("%s.yaml" % ten_cau_hinh))
    ung_vien = []
    if cfg["retrieval"]["mode"] != "none":
        ung_vien, _phu = tx.truy_xuat(van_ban, cfg)
        _vach("BUOC 2 — TRUY XUAT BANG CHUNG (%s)" % cfg["nhan_bao_cao"])
        for i, ma in enumerate(ung_vien[:10], 1):
            print("    %2d. %-12s %s" % (i, ma, (kho_theo_ma.get(ma, {}).get("ten") or "")[:46]))
        if len(ung_vien) > 10:
            print("    ... va %d ung vien nua" % (len(ung_vien) - 10))

    tin = prompt.dung(van_ban[:6000], ung_vien, kho_theo_ma, gon=True)
    t0 = time.time()
    dau_ra = llm.goi(tin, cfg["model"]["name"], cfg["model"]["temperature"],
                     cfg["model"]["num_ctx"])
    pred, bang_chung, loi = ground.rang_buoc(dau_ra, ung_vien)

    _vach("KET QUA (khong co nhan de doi chieu)")
    print("  du doan   : %s" % pred)
    for bc in bang_chung[:2]:
        print("  bang chung: %s" % bc[:120])
    if loi:
        print("  ghi chu   : %s" % loi)
    print("  thoi gian : %.0f giay" % (time.time() - t0))
    print()
    print("  LUU Y: he thong tra loi cau \"log nay the hien Technique nao\",")
    print("  KHONG phai \"log nay co doc hai khong\". Phan phat hien nhi phan da")
    print("  bi bo o muc 1 ke hoach. Tren log binh thuong no van se chi ra mot")
    print("  Technique nao do, va do khong phai loi cua mo hinh ma la gioi han")
    print("  cua bai toan da dat ra.")
    return pred


def chay_mot(r, ten_cau_hinh, tx, kho_theo_ma, in_chi_tiet=True):
    cfg, _h = config.doc(paths.CONFIGS / ("%s.yaml" % ten_cau_hinh))
    co_truy_xuat = cfg["retrieval"]["mode"] != "none"

    su_kien = evtx.doc_su_kien(paths.tep_cua_so(r))
    van_ban = evtx.tom_tat(su_kien)
    van_ban_gon = evtx.tom_tat_gon(su_kien, ky_tu_toi_da=6000)

    ung_vien = []
    if co_truy_xuat:
        ung_vien, _phu = tx.truy_xuat(van_ban, cfg)

    if in_chi_tiet:
        _vach("BUOC 2 — TRUY XUAT BANG CHUNG (%s)" % cfg["nhan_bao_cao"])
        if not co_truy_xuat:
            print("  Cau hinh nay KHONG truy xuat. Mo hinh tra loi theo tri nho.")
        else:
            print("  %d ung vien tu kho %d Technique:" % (len(ung_vien), len(kho_theo_ma)))
            for i, ma in enumerate(ung_vien[:10], 1):
                muc = kho_theo_ma.get(ma, {})
                danh = "  <-- NHAN DUNG" if ma.split(".")[0] == r["technique_parent"] else ""
                print("    %2d. %-12s %-42s%s" % (i, ma, (muc.get("ten") or "")[:42], danh))
            if len(ung_vien) > 10:
                print("    ... va %d ung vien nua" % (len(ung_vien) - 10))
            o_trong = r["technique_parent"] in {m.split(".")[0] for m in ung_vien}
            print("  Nhan dung %s trong danh sach ung vien."
                  % ("CO" if o_trong else "KHONG"))

    tin = prompt.dung(van_ban_gon, ung_vien, kho_theo_ma, gon=True)
    co = sum(len(m["content"]) for m in tin)
    t0 = time.time()
    dau_ra = llm.goi(tin, cfg["model"]["name"], cfg["model"]["temperature"],
                     cfg["model"]["num_ctx"])
    tre = time.time() - t0
    pred, bang_chung, loi = ground.rang_buoc(dau_ra, ung_vien)

    if in_chi_tiet:
        _vach("BUOC 3 — HOI MO HINH")
        print("  prompt %d ky tu (~%d token), %s, %.0f giay"
              % (co, co // 4, cfg["model"]["name"], tre))
        print("  tra loi tho: %s" % dau_ra.strip()[:300])

        _vach("BUOC 4 — RANG BUOC THEO BANG CHUNG")
        if not co_truy_xuat:
            print("  Khong co ung vien nen KHONG rang buoc duoc gi.")
            print("  Day chinh la cho mo hinh co the doc ra ma khong ton tai.")
        elif loi:
            print("  %s" % loi)
        else:
            print("  Moi ma deu nam trong danh sach ung vien.")

    return {"cau_hinh": cfg["nhan_bao_cao"], "pred": pred,
            "bang_chung": bang_chung, "loi": loi, "tre": tre,
            "co_ung_vien": bool(ung_vien)}


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m src.demo")
    p.add_argument("window_id", nargs="?")
    p.add_argument("--cau-hinh", default="B20")
    p.add_argument("--so-sanh", action="store_true",
                   help="chay ca A va B20 tren cung cua so")
    p.add_argument("--liet-ke", action="store_true")
    p.add_argument("--tep", help="duong dan toi mot tep .evtx bat ky")
    p.add_argument("--dan", action="store_true",
                   help="dan van ban log, ket thuc bang Ctrl+Z roi Enter")
    p.add_argument("--bat-may", type=int, metavar="PHUT",
                   help="bat log cua chinh may nay, N phut gan nhat")
    p.add_argument("--kenh", default="Security")
    a = p.parse_args(argv)

    if a.liet_ke:
        with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
            for r in list(csv.DictReader(f))[:40]:
                print("  %-12s %-6s %-12s %s" % (r["window_id"], r["split"],
                                                 r["technique"], r["technique_name"][:40]))
        return 0
    nguon_tu_do = None
    if a.bat_may:
        _vach("BAT LOG TU MAY NAY — %d phut gan nhat, kenh %s" % (a.bat_may, a.kenh))
        tep = bat_log_may(a.bat_may, a.kenh)
        sk = evtx.doc_su_kien(tep)
        if not sk:
            raise SystemExit("Khong doc duoc su kien nao. Thu tang so phut.")
        print("  doc duoc %d su kien" % len(sk))
        nguon_tu_do = evtx.tom_tat(sk)
    elif a.tep:
        _vach("DOC TEP %s" % a.tep)
        sk = evtx.doc_su_kien(a.tep)
        print("  doc duoc %d su kien" % len(sk))
        nguon_tu_do = evtx.tom_tat(sk)
    elif a.dan:
        print("Dan van ban log vao day. Xong thi Ctrl+Z roi Enter (Windows).")
        nguon_tu_do = sys.stdin.read()

    if nguon_tu_do is not None:
        kho_theo_ma = {d["ma"]: d for d in kb.nap()}
        tx = TruyXuat(dung_vector=False, in_ra=False)
        _vach("BUOC 1 — VAN BAN DUA VAO")
        for d in nguon_tu_do.splitlines()[:8]:
            print("  %s" % d[:100])
        print("  ... (%d ky tu)" % len(nguon_tu_do))
        chay_tu_do(nguon_tu_do, a.cau_hinh, tx, kho_theo_ma)
        return 0

    if not a.window_id:
        p.error("thieu window_id (xem --liet-ke), hoac dung --tep / --dan / --bat-may")

    r = _doc_dong(a.window_id)
    kho_theo_ma = {d["ma"]: d for d in kb.nap()}
    tx = TruyXuat(dung_vector=False, in_ra=False)

    _vach("BUOC 1 — CUA SO LOG")
    su_kien = evtx.doc_su_kien(paths.tep_cua_so(r))
    vb = evtx.tom_tat(su_kien)
    print("  %s | %s su kien | tap %s" % (r["window_id"], r["n_events"], r["split"]))
    for d in vb.splitlines()[:6]:
        print("  %s" % d)
    print("  ...")
    print("  (duong dan va ten tep KHONG duoc dua vao pipeline: moc tam thuong")
    print("   doc ten tep dat 31,2% macro, nen de lo la tu cham diem minh)")

    if a.so_sanh:
        kq = []
        for ten in ("A", "B20"):
            kq.append(chay_mot(r, ten, tx, kho_theo_ma, in_chi_tiet=True))
        _vach("KET QUA — NHAN DUNG: %s (%s)" % (r["technique"], r["technique_name"]))
        for k in kq:
            dung = k["pred"] and r["technique_parent"] in {
                m.split(".")[0] for m in k["pred"]}
            print("  %-6s %-26s %-8s %5.0fs  %s"
                  % (k["cau_hinh"], str(k["pred"]), "DUNG" if dung else "sai",
                     k["tre"], k["loi"] or ""))
            for bc in k["bang_chung"][:1]:
                print("         bang chung: %s" % bc[:NGAN])
    else:
        k = chay_mot(r, a.cau_hinh, tx, kho_theo_ma)
        _vach("KET QUA")
        print("  nhan dung : %s (%s)" % (r["technique"], r["technique_name"]))
        print("  du doan   : %s" % k["pred"])
        for bc in k["bang_chung"][:2]:
            print("  bang chung: %s" % bc[:120])
    return 0


if __name__ == "__main__":
    sys.exit(main())
