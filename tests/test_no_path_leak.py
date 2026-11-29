# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Kiểm tra rò rỉ nhãn qua tên tệp
    2. Đối chiếu đầu ra chuẩn hoá với danh sách chuỗi cấm

Ghi chú:
    Kiem tra ro ri ten tep (muc 6.7 ke hoach).

    Ly do: moc tam thuong B5 o muc 5.1 dat 35,2% macro chi bang cach doc token trong
    ten tep, gap gan ba lan moc hop le manh nhat (13,1%). Neu mot manh duong dan lot
    vao van ban dua cho mo hinh thi moi con so phia sau deu vo nghia.

    Hom nay test nay kiem duoc bo doi chieu duong va am tren chinh manifest. Khi khau
    chuan hoa xong (tuan 1-2) no tu dong kiem luon dau ra that.

    Chay:  python tests/test_no_path_leak.py      hoac   pytest tests/
"""
import csv
import io
import sys

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from src import leak, paths  # noqa: E402

SO_CUA_SO_THU = 40


def _doc():
    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def test_doi_chieu_duong_bat_duoc_ro_ri():
    """Cam mot manh ten tep vao van ban thi phai bi bat."""
    r = _doc()[0]
    ban = "4625 logon failure. Nguon: %s" % r["path"]
    thay = leak.tim_ro_ri(ban, r)
    assert thay, "khong bat duoc ro ri du da cam ca duong dan vao"


def test_doi_chieu_duong_bat_duoc_ma_hiem():
    r = _doc()[0]
    ban = "su kien xay ra trong mau %s" % leak.ma_hiem(r)[0]
    thay = leak.tim_ro_ri(ban, r, chi_ma_hiem=True)
    assert thay, "khong bat duoc ma dinh danh"


def test_doi_chieu_am_khong_bao_gia():
    """Van ban log that, khong co manh duong dan nao, phai sach."""
    r = _doc()[0]
    ban = ("EventID 4625 Channel Security Provider Microsoft-Windows-Security-Auditing "
           "LogonType 3 Status 0xC000006D")
    thay = leak.tim_ro_ri(ban, r)
    assert not thay, "bao dong gia tren van ban sach: %s" % thay


def test_moi_dong_deu_sinh_duoc_chuoi_cam():
    rong = [r["window_id"] for r in _doc() if not leak.chuoi_cam(r)]
    assert not rong, "co dong khong sinh duoc chuoi cam nao: %s" % rong[:10]


def test_dau_ra_chuan_hoa_sach():
    """Kiem dau ra that cua khau chuan hoa. Bo qua chung nao khau do chua viet."""
    try:
        from src.normalize import evtx
    except Exception as e:
        print("        (bo qua: chua nap duoc src.normalize.evtx - %s)" % e)
        return
    dong = [r for r in _doc() if r["split"] == "dev"][:SO_CUA_SO_THU]
    ban = []
    for r in dong:
        try:
            vb = evtx.chuan_hoa(paths.tep_cua_so(r))
        except NotImplementedError:
            print("        (bo qua: khau chuan hoa chua viet - tuan 1-2)")
            return
        xau = leak.tim_ro_ri(vb, r)
        if xau:
            ban.append((r["window_id"], xau[:3]))
    assert not ban, "%d/%d cua so dev co ro ri: %s" % (len(ban), len(dong), ban[:5])


if __name__ == "__main__":
    from _chay import chay

    print("test_no_path_leak.py")
    sys.exit(chay(dict(globals())))
