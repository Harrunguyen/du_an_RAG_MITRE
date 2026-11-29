# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Đọc và kiểm tra tệp cấu hình YAML
    2. Băm sha256 tệp cấu hình để truy nguyên được kết quả
    3. Chặn cấu hình không hợp lệ trước khi chạy

Ghi chú:
    Doc file cau hinh YAML, kiem tra, va bam sha256.

    Nam cong tac cua muc 3.6 bao cao giua ky nam trong file nay chu khong phai nam
    script khac nhau. Config hash di vao moi file ket qua de truy nguoc duoc.
"""
import hashlib
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    raise SystemExit("Thieu PyYAML. Chay: pip install pyyaml")

MODE_HOP_LE = {"none", "flat", "hierarchical"}
# Dong mo ta moi ung vien trong prompt lay tu dau. Khong ghi thi mac dinh
# "mo_ta", tuc la y nguyen hanh vi cua moi cau hinh da chay truoc 13/11/2026.
KIEU_UNG_VIEN_HOP_LE = {"mo_ta", "phat_hien", "ca_hai"}


def doc(duong_dan):
    """Tra ve (cau_hinh, sha256_cua_file). Bam tren byte tho de doi mot dau cach
    cung ra hash khac, dung voi tinh than 'truy nguoc duoc'."""
    duong_dan = Path(duong_dan)
    tho = duong_dan.read_bytes()
    cfg = yaml.safe_load(tho.decode("utf-8"))
    kiem_tra(cfg, duong_dan)
    return cfg, hashlib.sha256(tho).hexdigest()


def kiem_tra(cfg, nguon=""):
    loi = []
    for khoa in ("name", "retrieval", "triage", "model"):
        if khoa not in cfg:
            loi.append("thieu truong '%s'" % khoa)
    if loi:
        raise ValueError("%s: %s" % (nguon, "; ".join(loi)))

    r = cfg["retrieval"]
    for khoa in ("mode", "n_tactics", "probe_depth", "rerank", "top_techniques"):
        if khoa not in r:
            loi.append("thieu retrieval.%s" % khoa)
    if r.get("mode") not in MODE_HOP_LE:
        loi.append("retrieval.mode phai thuoc %s" % sorted(MODE_HOP_LE))
    if r.get("mode") == "hierarchical" and not r.get("n_tactics"):
        loi.append("mode hierarchical thi n_tactics phai > 0")
    if r.get("rerank") and not r.get("rerank_depth"):
        loi.append("bat rerank thi phai ghi ro rerank_depth")
    if r.get("mode") == "none" and r.get("top_techniques"):
        loi.append("mode none thi khong duoc dua Technique nao vao prompt")

    p = cfg.get("prompt") or {}
    kieu = p.get("ung_vien_van_ban", "mo_ta")
    if kieu not in KIEU_UNG_VIEN_HOP_LE:
        loi.append("prompt.ung_vien_van_ban phai thuoc %s, nhan duoc %r"
                   % (sorted(KIEU_UNG_VIEN_HOP_LE), kieu))
    if kieu != "mo_ta" and not cfg["retrieval"].get("top_techniques"):
        loi.append("prompt.ung_vien_van_ban chi co nghia khi co ung vien")
    dai = p.get("dai_ung_vien")
    if dai is not None and not (isinstance(dai, int) and 100 <= dai <= 2000):
        loi.append("prompt.dai_ung_vien phai la so nguyen trong khoang 100-2000")

    m = cfg["model"]
    if m.get("temperature") != 0:
        loi.append("temperature phai la 0: de tai do tinh on dinh bang 3 lan chay, "
                   "khong bang nhiet do")

    if loi:
        raise ValueError("%s: %s" % (nguon, "; ".join(loi)))
    return True
