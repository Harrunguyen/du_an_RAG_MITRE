# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Gom mọi đường dẫn của dự án về một chỗ duy nhất

Ghi chú:
    Duong dan goc cua du an.

    Moi module khac lay duong dan tu day chu khong hard-code, de khi doi cho dat
    du lieu chi phai sua mot noi.
"""
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent

LABELS = GOC / "labels"
CONFIGS = GOC / "configs"
DATA = GOC / "data"
RESULTS = GOC / "results"
TESTS = GOC / "tests"

MANIFEST_EVTX = LABELS / "manifest_evtx.csv"
MANIFEST_APT29 = LABELS / "manifest_apt29.csv"
TEST_SET_SHA256 = LABELS / "test_set_sha256.txt"
ATTACK_VERSION = LABELS / "attack_version.txt"
ATTACK_JSON = DATA / "attack" / "enterprise-attack-20.1.json"

# Cong 2 (muc 7.1 ke hoach): tap test chi duoc mo mot lan. src/run.py tu choi
# chay voi --split test cho den khi tep nay ton tai.
CO_MO_TAP_TEST = LABELS / "GATE2_DA_MO.txt"

# Bo du lieu EVTX. Cot 'path' trong manifest_evtx.csv la duong dan tuong doi so
# voi thu muc nay. Ghim bang labels/evtx_dataset_version.txt.
GOC_EVTX = DATA / "raw" / "evtx" / "EVTX-to-MITRE-Attack-master"
EVTX_DATASET_VERSION = LABELS / "evtx_dataset_version.txt"


def tep_cua_so(row):
    """Duong dan tuyet doi toi tep .evtx cua mot dong manifest."""
    return GOC_EVTX / row["path"]
