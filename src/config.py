"""Doc file cau hinh YAML, kiem tra, va bam sha256.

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

    m = cfg["model"]
    if m.get("temperature") != 0:
        loi.append("temperature phai la 0: de tai do tinh on dinh bang 3 lan chay, "
                   "khong bang nhiet do")

    if loi:
        raise ValueError("%s: %s" % (nguon, "; ".join(loi)))
    return True
