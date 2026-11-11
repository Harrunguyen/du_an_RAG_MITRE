"""Mot entrypoint duy nhat cho moi thi nghiem (muc 6.4 ke hoach).

    python -m src.run --config configs/C.yaml --dataset evtx --split dev --seed 1

Khong con moi thi nghiem mot script. Khac biet giua cac cau hinh nam trong file
YAML, khong nam trong ma nguon.
"""
import argparse
import csv
import io
import sys
import time
from datetime import datetime

from . import attack, config, paths, schema


def doc_manifest(dataset, split):
    tep = paths.MANIFEST_EVTX if dataset == "evtx" else paths.MANIFEST_APT29
    if not tep.exists():
        raise SystemExit("Chua co %s" % tep)
    with io.open(tep, encoding="utf-8-sig") as f:
        dong = [r for r in csv.DictReader(f) if r["split"] == split]
    if not dong:
        raise SystemExit("Khong co dong nao voi split=%s trong %s" % (split, tep))
    return dong


def chan_cong_2(split):
    """Cong 2 (muc 7.1): tap test chi duoc mo MOT lan, sau khi moi sieu tham so
    da khoa. Chan bang may chu khong bang tri nho."""
    if split != "test":
        return
    if paths.CO_MO_TAP_TEST.exists():
        return
    raise SystemExit(
        "TU CHOI mo tap test.\n"
        "Cong 2 chua mo. Truoc khi mo, lam du ba viec:\n"
        "  1. Pipeline chay dau-cuoi tren --split dev, va hai test trong tests/ deu xanh.\n"
        "  2. Moi sieu tham so da khoa; tu luc nay khong sua nua.\n"
        "  3. Doi chieu sha256 danh sach id tap test:\n"
        "       python -m src.run --kiem-sha\n"
        "Lam xong thi tao tep %s, ghi vao do ngay mo va ly do.\n"
        "Ghi them ngay mo vao docs/README.md." % paths.CO_MO_TAP_TEST)


def kiem_sha():
    import hashlib
    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        ids = sorted(r["window_id"] for r in csv.DictReader(f) if r["split"] == "test")
    thuc = hashlib.sha256("\n".join(ids).encode()).hexdigest()
    ghim = paths.TEST_SET_SHA256.read_text(encoding="utf-8").strip()
    print("tren dia: %s  (%d id)" % (thuc, len(ids)))
    print("da ghim : %s" % ghim)
    print("KHOP" if thuc == ghim else "LECH - tap test da bi doi, dung lai va tim hieu")
    return 0 if thuc == ghim else 1


def chay(cfg, config_hash, dataset, split, seed, gioi_han):
    """Vong chay chinh. Cac khau duoi day lam o tuan 1-4 theo muc 7.2."""
    from .normalize import evtx as chuan_hoa_evtx  # noqa: F401
    from . import window  # noqa: F401
    from .retrieve import hybrid  # noqa: F401
    from .generate import prompt, ground  # noqa: F401

    dong = doc_manifest(dataset, split)
    if gioi_han:
        dong = dong[:gioi_han]

    ket_qua = {
        "run_id": schema.tao_run_id(cfg["name"], dataset, split, seed),
        "config_hash": config_hash,
        "config": cfg,
        "code_commit": schema.lay_commit(),
        "dataset": dataset,
        "split": split,
        "attack_version": schema.doc_attack_version(),
        "model": cfg["model"]["name"],
        "seed": seed,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "finished_at": None,
        "predictions": [],
    }

    for r in dong:
        t0 = time.time()
        raise NotImplementedError(
            "Khau chuan hoa va truy xuat chua viet (tuan 1-4, muc 7.2). "
            "Khung nay da san sang nhan chung."
        )

    ket_qua["finished_at"] = datetime.now().isoformat(timespec="seconds")
    return schema.ghi(ket_qua)


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m src.run")
    p.add_argument("--config")
    p.add_argument("--dataset", choices=["evtx", "apt29"], default="evtx")
    p.add_argument("--split", choices=["dev", "test"], default="dev")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--limit", type=int, default=0,
                   help="chi chay N cua so dau, de thu nhanh")
    p.add_argument("--kiem-sha", action="store_true",
                   help="doi chieu sha256 danh sach id tap test roi thoat")
    a = p.parse_args(argv)

    if a.kiem_sha:
        return kiem_sha()
    if not a.config:
        p.error("thieu --config")

    chan_cong_2(a.split)
    attack.kiem_sha256()
    cfg, config_hash = config.doc(a.config)
    dich = chay(cfg, config_hash, a.dataset, a.split, a.seed, a.limit)
    print("Da ghi %s" % dich)
    return 0


if __name__ == "__main__":
    sys.exit(main())
