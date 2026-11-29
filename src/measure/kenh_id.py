# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Tách Event ID thành một kênh đối sánh riêng
    2. Lọc giữ các mã hiếm rồi hợp nhất điểm với BM25
    3. Đo hiệu quả của kênh này trên tập phát triển

Ghi chú:
    Do thu: tach Event ID thanh MOT KENH DOI SANH RIENG, hop nhat voi BM25.

    Van de can khac phuc: log noi "EventID=4688, 4778, 5142", doan tri thuc noi
    "Remote Services" - khong co tu nao trung, nen BM25 bat tay khong. Nhung kho
    tri thuc CO Event ID nam trong phan Phat hien (471/706 Technique). Van de la
    BM25 tron chung vao hang nghin tu van xuoi nen tin hieu bi chim.

    Phep thu truoc (src/measure/trong_so.py) chi doi trong so TRONG CUNG mot tui tu
    nen khong the bac cau noi nay. Day la mot kenh khac han.

    Trong so IDF la bat buoc: ID Sysmon "1" co mat o 269 Technique, "4688" o 106,
    nen khop vao do gan nhu vo nghia; khop "5142" moi co thong tin.

    Phep do nay KHONG goi LLM.

        python -m src.measure.kenh_id

    KY LUAT: chi do tren tap dev. Y tuong nghi ra SAU khi mo Cong 2.
"""
import collections
import csv
import io
import math
import re
import sys

from .. import paths
from ..kb import build as kb
from ..normalize import evtx as nz
from ..retrieve.bm25 import BM25
from . import stats

RE_ID = re.compile(
    r"(?:EventCode|Event ID|EventID|event_id)\s*[=:]?\s*"
    r"((?:\d{1,5})(?:\s*,\s*\d{1,5})*)", re.I)


def ids_trong(t):
    ra = set()
    for m in RE_ID.finditer(t or ""):
        ra |= set(re.findall(r"\d{1,5}", m.group(1)))
    return ra


def ids_cua_log(su_kien):
    ra = set()
    for e in su_kien:
        for k, v in e.items():
            if re.search(r"event_?id", k, re.I):
                ra.add(str(v).strip())
    return ra


def _chuan(x):
    m = max(x) if x else 0.0
    return [v / m for v in x] if m > 0 else list(x)


def chay(cac_alpha=(0.0, 0.25, 0.5, 1.0, 2.0, 4.0), dung_idf=True):
    kho = kb.nap()
    ma = [d["ma"] for d in kho]
    bm = BM25([d["van_ban"] for d in kho])
    ids_kho = [ids_trong(d.get("phat_hien", "")) for d in kho]

    df = collections.Counter()
    for s in ids_kho:
        df.update(s)
    N = len(kho)
    idf = {i: math.log(1 + (N - c + 0.5) / (c + 0.5)) for i, c in df.items()}

    with io.open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        dev = [r for r in csv.DictReader(f) if r["split"] == "dev"]
    n = len(dev)

    mau = []
    for r in dev:
        su = nz.doc_su_kien(paths.tep_cua_so(r))
        mau.append((nz.tom_tat(su), ids_cua_log(su), r["technique_parent"]))
    print("Nap %d cua so dev, %d Technique (%d co Event ID)\n"
          % (n, N, sum(1 for s in ids_kho if s)))

    kq = {}
    for a in cac_alpha:
        t8, t20 = [], []
        for vb, ids_log, nc in mau:
            d_bm = _chuan(bm.diem(vb))
            if a:
                d_id = [sum(idf[x] if dung_idf else 1.0
                            for x in (s & ids_log)) for s in ids_kho]
                d_id = _chuan(d_id)
                tong = [d_bm[i] + a * d_id[i] for i in range(N)]
            else:
                tong = d_bm
            thu = sorted(range(N), key=lambda i: -tong[i])[:20]
            cha = [ma[i].split(".")[0] for i in thu]
            t8.append(1 if nc in cha[:8] else 0)
            t20.append(1 if nc in cha[:20] else 0)
        kq[a] = (t8, t20)
        print("  da do alpha=%s" % a)

    goc = kq[0.0]
    print()
    print("%-10s %-14s %-16s %s"
          % ("alpha", "hit@8 tho", "hit@20 tho", "McNemar hit@20 so voi alpha=0"))
    print("-" * 86)
    for a, (t8, t20) in kq.items():
        s8 = 100.0 * sum(t8) / n
        s20 = 100.0 * sum(t20) / n
        if a == 0.0:
            so = "-"
        else:
            p, b, c = stats.mcnemar_tu_ket_qua(t20, goc[1])
            so = "hon %d / kem %d, p = %.4f%s" % (b, c, p, "  **" if p < 0.05 else "")
        print("%-10s %-14s %-16s %s"
              % (a, "%.1f%%" % s8, "%.1f%% (%d/%d)" % (s20, sum(t20), n), so))
    print()
    print("Tran ly thuyet cua kenh nay: 76,5%% (7 cua so truot co cau noi Event ID)")
    print("IDF: %s" % ("co" if dung_idf else "KHONG"))
    return 0


if __name__ == "__main__":
    sys.exit(chay(dung_idf="--khong-idf" not in sys.argv))
