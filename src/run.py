# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Đọc manifest và chặn tập kiểm tra cho tới khi Cổng 2 được mở
    2. Chạy vòng thí nghiệm, có lưu điểm dừng để chạy lại không mất tiến trình
    3. Nhận tham số dòng lệnh và khởi chạy

Ghi chú:
    Mot entrypoint duy nhat cho moi thi nghiem (muc 6.4 ke hoach).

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


# ------------------------------------------------------------------------
# 1. Đọc manifest và chặn tập kiểm tra cho tới khi Cổng 2 được mở
# ------------------------------------------------------------------------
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


# ------------------------------------------------------------------------
# 2. Chạy vòng thí nghiệm, có lưu điểm dừng để chạy lại không mất tiến trình
# ------------------------------------------------------------------------
def chay(cfg, config_hash, dataset, split, seed, gioi_han):
    """Vong chay chinh: chuan hoa -> truy xuat -> prompt -> grounding -> JSON."""
    import time as _t

    from .generate import ground, llm, prompt
    from .kb import build as kb
    from .normalize import evtx as chuan_hoa_evtx
    from .retrieve.hybrid import TruyXuat

    dong = doc_manifest(dataset, split)
    if gioi_han:
        dong = dong[:gioi_han]

    co_truy_xuat = cfg["retrieval"]["mode"] != "none"
    # dung_vector=False la lua chon co can cu, khong phai bo sot: muc 5.9 do duoc
    # nhung vector thua BM25 (56,8% so voi 22-27%, p = 0,00004) va tron vao chi
    # keo xuong. Khau truy xuat vi vay chay BM25 thuan.
    tx = TruyXuat(dung_vector=False, in_ra=True) if co_truy_xuat else None
    kho_theo_ma = {d["ma"]: d for d in kb.nap()} if co_truy_xuat else {}

    # Dong mo ta moi ung vien trong prompt lay tu dau. Khong ghi trong cau hinh
    # thi la "mo_ta", tuc y nguyen hanh vi cua cac luot chay truoc 13/11/2026.
    _p = cfg.get("prompt") or {}
    kieu_ung_vien = _p.get("ung_vien_van_ban", "mo_ta")
    dai_ung_vien = _p.get("dai_ung_vien")
    if co_truy_xuat:
        print("  dong ung vien lay tu: %s | han muc: %s ky tu"
              % (kieu_ung_vien, dai_ung_vien or "mac dinh"))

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

    # Tiep tuc tu diem dung neu co. Khop theo run_id va config_hash, nen chay
    # lai dung lenh cu la tiep tuc, chay lenh khac la bat dau lai.
    da_co = schema.doc_do_dang(ket_qua["run_id"], config_hash)
    # so_da_co phai chot TRUOC, vi ket_qua["predictions"] va da_co la CUNG mot
    # danh sach — khong chot thi mau so cua tien do phinh len theo.
    so_da_co = len(da_co)
    if da_co:
        ket_qua["predictions"] = da_co
        xong = {p["window_id"] for p in da_co}
        dong = [r for r in dong if r["window_id"] not in xong]
        print("  tiep tuc tu diem dung: da co %d cua so, con %d"
              % (so_da_co, len(dong)))

    for k, r in enumerate(dong, 1):
        t0 = _t.time()
        pred = None
        loi = None
        ung_vien = []
        try:
            # Doc tep MOT lan, dung ra hai ban: ban day du de truy xuat (dung
            # ban da do o muc 5.x), ban gon de dua vao prompt. Ban gon ngan hon
            # 43% ma do chinh xac truy xuat y het, nen tiet kiem duoc thoi gian
            # nap prompt — khau chiem phan lon do tre khi chay tren CPU.
            su_kien = chuan_hoa_evtx.doc_su_kien(paths.tep_cua_so(r))
            van_ban = chuan_hoa_evtx.tom_tat(su_kien)
            # Chan 6.000 ky tu cho phan log trong prompt. Trung vi ban gon chi
            # 1.242 ky tu nen muc nay khong dung toi da so cua so; no chi cat
            # duoi dai. Khau truy xuat van doc ban day du, nen cat o day khong
            # anh huong so lieu truy xuat da do.
            van_ban_gon = chuan_hoa_evtx.tom_tat_gon(su_kien, ky_tu_toi_da=6000)
            if tx is not None:
                ung_vien, _phu = tx.truy_xuat(van_ban, cfg)
            tin = prompt.dung(van_ban_gon, ung_vien, kho_theo_ma, gon=True,
                              kieu=kieu_ung_vien, dai=dai_ung_vien)
            dau_ra = llm.goi(tin, cfg["model"]["name"],
                             cfg["model"]["temperature"], cfg["model"]["num_ctx"])
            pred, _bc, loi = ground.rang_buoc(dau_ra, ung_vien)
        except Exception as e:                       # mot cua so hong khong duoc
            loi = "%s: %s" % (type(e).__name__, str(e)[:200])   # lam hong ca luot

        gold = [r["technique"]]
        hang = None
        if ung_vien and r["technique"] in ung_vien:
            hang = ung_vien.index(r["technique"]) + 1

        ket_qua["predictions"].append({
            "window_id": r["window_id"],
            "gold": gold,
            "gold_parent": [r["technique_parent"]],
            "gold_tactics": [t for t in r["tactic_hop_le"].split(";") if t],
            "pred": pred,
            "candidates": ung_vien,
            "rank_of_gold": hang,
            "n_events": int(r["n_events"]),
            "latency_s": round(_t.time() - t0, 2),
            "error": loi,
        })
        if k % 10 == 0 or k == len(dong):
            schema.ghi_do_dang(ket_qua)
            print("  %d/%d cua so" % (len(ket_qua["predictions"]),
                                      len(dong) + so_da_co), flush=True)

    ket_qua["finished_at"] = datetime.now().isoformat(timespec="seconds")
    return schema.ghi(ket_qua)


# ------------------------------------------------------------------------
# 3. Nhận tham số dòng lệnh và khởi chạy
# ------------------------------------------------------------------------
def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m src.run")
    p.add_argument("--config")
    p.add_argument("--dataset", choices=["evtx", "apt29"], default="evtx")
    p.add_argument("--split", choices=["dev", "test"], default="dev")
    # --seed CHI de dat ten luot chay. CO Y khong truyen xuong Ollama: ba lan
    # lap ton tai de do dao dong tu than cua mo hinh. Truyen seed xuong la ep
    # ba luot ra ket qua y het nhau, va con so "do on dinh" tro thanh vo nghia.
    # O giua ky, cung mot cau hinh chay hai lan da lech 26 trong 50 cua so du
    # temperature = 0; day chinh la thu can do.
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
