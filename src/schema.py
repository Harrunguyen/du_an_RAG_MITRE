# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Định nghĩa cấu trúc tệp kết quả thí nghiệm
    2. Ghi kèm mã băm cấu hình, mã commit và phiên bản ATT&CK
    3. Từ chối ghi đè lên kết quả đã có

Ghi chú:
    Schema file ket qua (muc 6.6 ke hoach).

    Nguyen tac: FILE KET QUA CHI CHUA DU DOAN THO, KHONG CHUA CHI SO. Moi con so
    trong bao cao do src/measure/ tinh lai tu cac file nay, nen sua cach tinh khong
    can chay lai mo hinh, va khong co con so nao trong bao cao ma khong truy duoc ve
    mot run_id.

    Mot luot goi loi ghi 'error' va 'pred': null, KHONG bo dong do di. Day chinh la
    ly do o giua ky phai giai thich mau so 44 thay vi 50.
"""
import json
import subprocess
from datetime import datetime, timezone

from . import paths

KHOA_BAT_BUOC = [
    "run_id", "config_hash", "config", "code_commit", "dataset", "split",
    "attack_version", "model", "seed", "started_at", "finished_at", "predictions",
]
KHOA_DU_DOAN = [
    "window_id", "gold", "gold_parent", "gold_tactics", "pred", "candidates",
    "rank_of_gold", "n_events", "latency_s", "error",
]


def tao_run_id(ten_cau_hinh, dataset, split, seed, luc=None):
    luc = luc or datetime.now()
    return "%s-%s-%s-%s-s%d" % (luc.strftime("%Y%m%d"), ten_cau_hinh, dataset, split, seed)


def lay_commit():
    """Tra ve commit hien tai, hoac 'KHONG-CO-GIT' neu chua khoi tao git.
    Chay duoc ca khi chua co git, nhung file ket qua se ghi ro la khong truy duoc."""
    try:
        ra = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(paths.GOC),
                            capture_output=True, text=True, timeout=10)
        if ra.returncode == 0:
            return ra.stdout.strip()
    except Exception:
        pass
    return "KHONG-CO-GIT"


def doc_attack_version():
    for dong in paths.ATTACK_VERSION.read_text(encoding="utf-8").splitlines():
        if dong.startswith("tag:"):
            return dong.split(":", 1)[1].strip()
    return "KHONG-RO"


def kiem_tra(ket_qua):
    loi = []
    for k in KHOA_BAT_BUOC:
        if k not in ket_qua:
            loi.append("thieu khoa '%s'" % k)
    for i, p in enumerate(ket_qua.get("predictions", [])):
        for k in KHOA_DU_DOAN:
            if k not in p:
                loi.append("du doan %d thieu '%s'" % (i, k))
        if p.get("error") is None and p.get("pred") is None:
            loi.append("du doan %d: pred null ma error cung null" % i)
    if loi:
        raise ValueError("; ".join(loi[:20]))
    return True


def duong_dan_do_dang(run_id):
    return paths.RESULTS / ("%s.dang-chay.json" % run_id)


def ghi_do_dang(ket_qua):
    """Luu diem dung giua chung, de may tat hay tu cap nhat thi khong mat het.

    Them vao ngay 12/11/2026, sau khi Windows tu cap nhat lam mat 2 gio chay.
    """
    paths.RESULTS.mkdir(parents=True, exist_ok=True)
    tam = duong_dan_do_dang(ket_qua["run_id"])
    tam.write_text(json.dumps(ket_qua, ensure_ascii=False), encoding="utf-8")


def doc_do_dang(run_id, config_hash):
    """Tra ve danh sach du doan da co, neu diem dung khop cau hinh.

    Khong khop config_hash thi BO QUA — tron ket qua cua hai cau hinh khac nhau
    vao mot file con te hon la chay lai.
    """
    tam = duong_dan_do_dang(run_id)
    if not tam.exists():
        return []
    try:
        d = json.loads(tam.read_text(encoding="utf-8"))
    except Exception:
        return []
    if d.get("config_hash") != config_hash:
        print("  diem dung co nhung config_hash khac — bo qua, chay lai tu dau")
        return []
    return d.get("predictions", [])


def ghi(ket_qua):
    """Kiem tra roi ghi vao results/<run_id>.json. Tu choi ghi de."""
    kiem_tra(ket_qua)
    paths.RESULTS.mkdir(parents=True, exist_ok=True)
    dich = paths.RESULTS / ("%s.json" % ket_qua["run_id"])
    if dich.exists():
        raise FileExistsError("Da co %s. Doi seed hoac xoa tay; khong ghi de ket qua cu." % dich)
    dich.write_text(json.dumps(ket_qua, ensure_ascii=False, indent=2), encoding="utf-8")
    tam = duong_dan_do_dang(ket_qua["run_id"])
    if tam.exists():
        try:
            tam.unlink()
        except OSError:
            pass
    return dich
