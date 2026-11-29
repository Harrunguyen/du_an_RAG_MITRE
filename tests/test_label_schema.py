# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Kiểm tra tính hợp lệ của tệp nhãn
    2. Bảo đảm mọi Technique đều tồn tại và còn hiệu lực
    3. Bảo đảm mã cửa sổ không trùng nhau

Ghi chú:
    Kiem tra nhan (muc 6.7 ke hoach).

    Bat ba loi nhan da biet o muc 4.3 va 4.6:
      1. nhan wildcard T1098.xxx, T1110.xxx, T1135.xxx khong phai ma that;
      2. Technique da bi revoked hoac deprecated o ban 20.1;
      3. Tactic trong ten thu muc khong con hop le - 49 trong 266 cua so bi loi nay,
         nen gold Tactic phai lay tu STIX chu khong lay tu ten thu muc.

    Chay:  python tests/test_label_schema.py      hoac   pytest tests/
"""
import csv
import hashlib
import io
import re
import sys

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from src import attack, paths  # noqa: E402

RE_MA = re.compile(r"^T\d{4}(\.\d{3})?$")
COT = ["window_id", "path", "tactic_folder", "technique_raw", "technique",
       "technique_parent", "technique_name", "trang_thai", "tactic_hop_le",
       "tactic_khop", "n_events", "t_start", "t_end", "split", "label_tier"]


def _doc():
    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def test_du_cot():
    thieu = [c for c in COT if c not in _doc()[0]]
    assert not thieu, "manifest thieu cot: %s" % thieu


def test_window_id_khong_trung():
    ids = [r["window_id"] for r in _doc()]
    assert len(ids) == len(set(ids)), "window_id bi trung"


def test_khong_con_nhan_wildcard():
    xau = [(r["window_id"], r["technique"]) for r in _doc()
           if not RE_MA.match(r["technique"])]
    assert not xau, "nhan khong dung dang T####[.###]: %s" % xau[:10]


def test_technique_ton_tai_va_con_hieu_luc():
    idx = attack.nap()["tech"]
    xau = []
    for r in _doc():
        m = idx.get(r["technique"])
        if m is None:
            xau.append((r["window_id"], r["technique"], "khong co trong ban da ghim"))
        elif m["revoked"]:
            xau.append((r["window_id"], r["technique"], "revoked"))
        elif m["deprecated"]:
            xau.append((r["window_id"], r["technique"], "deprecated"))
    assert not xau, "%d dong co Technique khong dung duoc: %s" % (len(xau), xau[:10])


def test_technique_parent_dung():
    xau = []
    for r in _doc():
        cha = r["technique"].split(".")[0]
        if r["technique_parent"] != cha:
            xau.append((r["window_id"], r["technique"], r["technique_parent"]))
    assert not xau, "technique_parent sai: %s" % xau[:10]


def test_gold_tactic_lay_tu_stix_khong_lay_tu_thu_muc():
    """tactic_hop_le phai dung bang tap Tactic cua Technique do theo ban da ghim."""
    xau = []
    for r in _doc():
        theo_stix = set(attack.tactic_hop_le(r["technique"]))
        trong_manifest = {t for t in r["tactic_hop_le"].split(";") if t}
        if theo_stix != trong_manifest:
            xau.append((r["window_id"], sorted(theo_stix), sorted(trong_manifest)))
    assert not xau, "%d dong co tactic_hop_le lech voi STIX: %s" % (len(xau), xau[:5])


def test_co_tactic_khop_danh_dau_dung():
    """tactic_khop='KHONG' dung khi va chi khi Tactic thu muc khong con hop le."""
    xau = []
    for r in _doc():
        hop_le = set(attack.tactic_hop_le(r["technique"]))
        nen_la = "co" if r["tactic_folder"] in hop_le else "KHONG"
        if r["tactic_khop"] != nen_la:
            xau.append((r["window_id"], r["tactic_khop"], nen_la))
    assert not xau, "co danh dau sai: %s" % xau[:10]


def test_chia_tap_sach():
    dong = _doc()
    gia_tri = {r["split"] for r in dong}
    assert gia_tri <= {"dev", "test"}, "split la co gia tri la: %s" % gia_tri
    dev = {r["window_id"] for r in dong if r["split"] == "dev"}
    test = {r["window_id"] for r in dong if r["split"] == "test"}
    assert not (dev & test), "dev va test chong nhau"
    assert len(dev) + len(test) == len(dong), "co dong khong thuoc tap nao"


def test_sha256_tap_test_khop():
    """Tap test da khoa tu dau. Lech nghia la ai do da doi tap danh gia."""
    ids = sorted(r["window_id"] for r in _doc() if r["split"] == "test")
    thuc = hashlib.sha256("\n".join(ids).encode()).hexdigest()
    ghim = paths.TEST_SET_SHA256.read_text(encoding="utf-8").strip()
    assert thuc == ghim, "tap test da doi:\n  tren dia: %s\n  da ghim : %s" % (thuc, ghim)


def test_ban_stix_dung_ban_da_ghim():
    attack.kiem_sha256()


if __name__ == "__main__":
    from _chay import chay

    print("test_label_schema.py")
    sys.exit(chay(dict(globals())))
