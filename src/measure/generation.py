# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Đo độ chính xác khâu sinh từ tệp kết quả
    2. Tính micro, macro và khoảng tin cậy Wilson
    3. Đếm mã không dùng được và dự đoán phổ biến nhất

Ghi chú:
    Do khau sinh tu file ket qua (muc 6.6).

    Nguyen tac: file ket qua chi chua du doan tho; moi chi so trong bao cao do day
    tinh lai. Sua cach tinh khong can chay lai mo hinh.

    Hai muc cham, theo quyet dinh 11/11/2026:
      - muc Technique cha la SO CHINH (51 lop), vi 44 nhan wildcard von da quy ve cha;
      - ma day du bao cao kem (62 lop).

    Macro la trung binh theo lop, micro la trung binh theo cua so. Macro la so chinh
    vi phan bo lop rat lech.

    Mot luot loi (pred null) tinh la SAI chu khong bi loai khoi mau so. Day la ly do
    giua ky phai giai thich mau so 44 thay vi 50; lan nay khong lap lai.
"""
import collections
import json
import statistics as st
import sys

from .. import attack, paths
from . import stats as _st


def _doc(duong_dan):
    return json.loads(open(duong_dan, encoding="utf-8").read())


def _dung(p, muc):
    """Co dung khong, o muc da chon. pred null (loi) tinh la sai."""
    if not p["pred"]:
        return 0
    if muc == "cha":
        gold = p["gold_parent"][0]
        return 1 if gold in {m.split(".")[0] for m in p["pred"]} else 0
    return 1 if p["gold"][0] in p["pred"] else 0


def _nhan(p, muc):
    return p["gold_parent"][0] if muc == "cha" else p["gold"][0]


def do(duong_dan, muc="cha"):
    d = _doc(duong_dan)
    du = d["predictions"]
    n = len(du)
    dung = [_dung(p, muc) for p in du]
    theo_lop = collections.defaultdict(list)
    for p, c in zip(du, dung):
        theo_lop[_nhan(p, muc)].append(c)

    so_pred = [len(p["pred"]) for p in du if p["pred"] is not None]

    # Ti le ma khong dung duoc: khong co trong ban STIX da ghim, hoac da bi
    # revoked/deprecated. Day la loi ich cua RAG do duoc TRUC TIEP, tach khoi do
    # chinh xac: cau hinh co ung vien thi moi ma deu lay tu STIX nen ti le nay
    # bang 0 theo thiet ke; cau hinh A khong co gi de rang buoc nen mo hinh tu
    # doc ra ma, va co ma khong ton tai that.
    idx = attack.nap()["tech"]
    tong_ma = xau_ma = 0
    for p in du:
        for m in (p["pred"] or []):
            tong_ma += 1
            # ten bien phai khac 'muc' — 'muc' la tham so muc cham cua ham nay,
            # dat trung ten la ghi de no vao ket qua tra ve.
            mt = idx.get(m)
            if mt is None or mt["revoked"] or mt["deprecated"]:
                xau_ma += 1
    return {
        "run_id": d["run_id"],
        "cau_hinh": d["config"]["name"],
        "muc": muc,
        "n": n,
        "so_lop": len(theo_lop),
        "micro": sum(dung) / n,
        "micro_ktc": _st.wilson(sum(dung), n),
        "macro": st.mean(st.mean(v) for v in theo_lop.values()),
        "so_dung": sum(dung),
        "so_loi": sum(1 for p in du if p["error"]),
        "so_pred_rong": sum(1 for p in du if p["pred"] == []),
        "so_pred_trung_binh": (st.mean(so_pred) if so_pred else 0.0),
        "tre_trung_vi": st.median(p["latency_s"] for p in du),
        "so_ma": tong_ma,
        "so_ma_khong_dung_duoc": xau_ma,
        "ti_le_ma_khong_dung_duoc": (xau_ma / tong_ma) if tong_ma else 0.0,
        "doan_pho_bien_nhat": collections.Counter(
            m for p in du for m in (p["pred"] or [])).most_common(1),
        "dung_theo_cua_so": dung,
    }


def in_bang(kq):
    print("%-26s %-6s n=%-4d lop=%-3d  micro %5.1f%% (%4.1f-%4.1f)  macro %5.1f%%"
          % (kq["run_id"], kq["muc"], kq["n"], kq["so_lop"],
             100 * kq["micro"], 100 * kq["micro_ktc"][0], 100 * kq["micro_ktc"][1],
             100 * kq["macro"]))


def bao_cao(duong_dan):
    for muc in ("cha", "ma"):
        kq = do(duong_dan, muc)
        in_bang(kq)
    kq = do(duong_dan, "cha")
    print("  loi: %d | pred rong: %d | Technique moi luot: %.2f | tre trung vi: %.0fs"
          % (kq["so_loi"], kq["so_pred_rong"], kq["so_pred_trung_binh"], kq["tre_trung_vi"]))
    print("  ma khong dung duoc: %d/%d (%.1f%%)"
          % (kq["so_ma_khong_dung_duoc"], kq["so_ma"],
             100 * kq["ti_le_ma_khong_dung_duoc"]))
    if kq["doan_pho_bien_nhat"]:
        ma, c = kq["doan_pho_bien_nhat"][0]
        print("  doan pho bien nhat: %s, %d/%d cua so (%.1f%%)"
              % (ma, c, kq["n"], 100 * c / kq["n"]))
    return kq


if __name__ == "__main__":
    tep = sys.argv[1:] or sorted(str(p) for p in paths.RESULTS.glob("*.json")
                                 if "s99" not in p.name)
    for t in tep:
        bao_cao(t)
        print()
