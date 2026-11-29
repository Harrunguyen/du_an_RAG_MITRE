# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Nhúng kho tri thức và truy vấn bằng nomic-embed-text
    2. Lưu đệm vector để chạy lại không cần gọi Ollama
    3. Xếp hạng theo độ tương đồng cosin

Ghi chú:
    Truy xuat theo vector, nhung qua Ollama (nomic-embed-text).

    Goi thang HTTP bang thu vien chuan, khong them phu thuoc. Ho tro ca hai duong
    dan API cua Ollama: /api/embed (ban moi) va /api/embeddings (ban cu).

    Vector cua kho tri thuc duoc dem vao data/kb/, vi nhung 706 doan va nhung lai
    moi lan chay thi rat phi. Dem tu bo khi kho hoac ten mo hinh doi.

    Tu kiem truoc khi dung:
        python -m src.retrieve.vector --kiem
"""
import hashlib
import json
import math
import sys
import urllib.error
import urllib.request

from .. import paths

URL = "http://localhost:11434"
MO_HINH = "nomic-embed-text"
HET_GIO = 120

# nomic-embed-text (v1.5) duoc huan luyen VOI tien to nhiem vu. Nhung khong co
# tien to la dung sai cach, va chat luong truy xuat giam. Lan do dau tien ngay
# 11/11/2026 khong co tien to: vector dat 27,2% hit@8 so voi BM25 56,8%
# (p = 0,00004). Day la nghi pham so mot cho khoang cach do.
DUNG_TIEN_TO = True
TIEN_TO_TAI_LIEU = "search_document: "
TIEN_TO_TRUY_VAN = "search_query: "


def _hau_to():
    return "_tt" if DUNG_TIEN_TO else ""


def duong_dem(ten):
    """Hai cach nhung dung hai tep dem khac nhau, de so duoc A/B."""
    return paths.DATA / "kb" / ("vector_%s%s.json" % (ten, _hau_to()))


def _goi(duong, du_lieu):
    yc = urllib.request.Request(
        URL + duong, data=json.dumps(du_lieu).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(yc, timeout=HET_GIO) as r:
        return json.loads(r.read().decode("utf-8"))


def nhung(van_ban, mo_hinh=MO_HINH, tien_to=""):
    """Nhung mot chuoi thanh vector. Tra ve danh sach so thuc.

    tien_to: tien to nhiem vu cua nomic-embed-text. Chi them khi DUNG_TIEN_TO.
    """
    if tien_to and DUNG_TIEN_TO:
        van_ban = tien_to + van_ban
    try:
        d = _goi("/api/embed", {"model": mo_hinh, "input": van_ban})
        if "embeddings" in d:
            return d["embeddings"][0]
        if "embedding" in d:
            return d["embedding"]
    except urllib.error.HTTPError:
        pass  # ban Ollama cu khong co /api/embed, thu /api/embeddings ben duoi
    except urllib.error.URLError as e:
        raise SystemExit(
            "Khong noi duoc toi Ollama o %s (%s).\n"
            "Kiem tra: Ollama dang chay chua, va da co mo hinh chua:\n"
            "    ollama serve\n    ollama pull %s" % (URL, e.reason, mo_hinh))
    d = _goi("/api/embeddings", {"model": mo_hinh, "prompt": van_ban})
    return d["embedding"]


def _chuan_hoa(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v] if n else v


def cosine(a, b):
    """Hai vector DA chuan hoa thi tich vo huong chinh la cosine."""
    return sum(x * y for x, y in zip(a, b))


def _khoa(kho, mo_hinh):
    """Bam ca NOI DUNG doan, khong chi ma Technique.

    Bam theo ma thoi thi doi noi dung kho ma dem khong tu bo, va se dung vector
    cu cho doan moi. Day la loi da gap ngay 11/11/2026 khi them phan phat hien.
    """
    h = hashlib.sha256()
    h.update(mo_hinh.encode())
    h.update(b"tien_to=1" if DUNG_TIEN_TO else b"tien_to=0")
    for d in kho:
        h.update(b"\x00")
        h.update(d["ma"].encode())
        h.update(b"\x01")
        h.update(d["van_ban"].encode("utf-8"))
    return h.hexdigest()


def nhung_kho(kho, mo_hinh=MO_HINH, dung_dem=True, in_ra=True):
    """Nhung toan bo kho tri thuc, co dem. Tra ve danh sach vector da chuan hoa."""
    khoa = _khoa(kho, mo_hinh)
    dem = duong_dem("kho")
    if dung_dem and dem.exists():
        d = json.loads(dem.read_text(encoding="utf-8"))
        if d.get("khoa") == khoa:
            if in_ra:
                print("doc %d vector tu dem" % len(d["vector"]))
            return d["vector"]

    ra = []
    for i, muc in enumerate(kho, 1):
        ra.append(_chuan_hoa(nhung(muc["van_ban"], mo_hinh, TIEN_TO_TAI_LIEU)))
        if in_ra and i % 50 == 0:
            print("  da nhung %d/%d doan" % (i, len(kho)), flush=True)
    dem.parent.mkdir(parents=True, exist_ok=True)
    dem.write_text(json.dumps({"khoa": khoa, "mo_hinh": mo_hinh, "vector": ra}),
                   encoding="utf-8")
    if in_ra:
        print("da nhung %d doan, luu vao %s" % (len(ra), dem))
    return ra


def nhung_tactic(mo_hinh=MO_HINH, dung_dem=True, in_ra=True):
    """Nhung 15 doan Tactic, co dem."""
    from ..kb import build as kb
    tac = kb.nap_tactic()
    khoa = _khoa(tac, mo_hinh)
    dem = duong_dem("tactic")
    if dung_dem and dem.exists():
        d = json.loads(dem.read_text(encoding="utf-8"))
        if d.get("khoa") == khoa:
            return d["vector"]
    ra = [_chuan_hoa(nhung(t["van_ban"], mo_hinh, TIEN_TO_TAI_LIEU)) for t in tac]
    dem.parent.mkdir(parents=True, exist_ok=True)
    dem.write_text(json.dumps({"khoa": khoa, "vector": ra}), encoding="utf-8")
    if in_ra:
        print("da nhung %d doan Tactic" % len(ra))
    return ra


def nhung_cua_so(split="dev", mo_hinh=MO_HINH, in_ra=True):
    """Nhung van ban cua MOI cua so trong mot tap, luu theo window_id.

    Co bo dem nay thi moi thi nghiem xep hang ve sau chay duoc hoan toan ngoai
    tuyen, khong can goi Ollama nua. Chay lai chi nhung nhung cua so con thieu.
    """
    import csv

    from ..normalize import evtx

    dem = duong_dem("cua_so")
    cu = {}
    if dem.exists():
        cu = json.loads(dem.read_text(encoding="utf-8")).get("vector", {})

    with open(paths.MANIFEST_EVTX, encoding="utf-8-sig") as f:
        dong = [r for r in csv.DictReader(f) if r["split"] == split]
    thieu = [r for r in dong if r["window_id"] not in cu]
    if in_ra:
        print("tap %s: %d cua so, da co %d, can nhung %d"
              % (split, len(dong), len(dong) - len(thieu), len(thieu)))

    for i, r in enumerate(thieu, 1):
        vb = evtx.chuan_hoa(paths.tep_cua_so(r))
        cu[r["window_id"]] = _chuan_hoa(nhung(vb, mo_hinh, TIEN_TO_TRUY_VAN))
        if in_ra and i % 20 == 0:
            print("  %d/%d" % (i, len(thieu)), flush=True)

    dem.parent.mkdir(parents=True, exist_ok=True)
    dem.write_text(json.dumps({"mo_hinh": mo_hinh, "tien_to": DUNG_TIEN_TO,
                               "vector": cu}), encoding="utf-8")
    if in_ra:
        print("da luu %d vector cua so vao %s" % (len(cu), dem))
    return cu


def nap_dem_cua_so():
    """Doc bo dem vector cua so ung voi che do tien to hien tai. {} neu chua co."""
    dem = duong_dem("cua_so")
    if not dem.exists():
        return {}
    return json.loads(dem.read_text(encoding="utf-8")).get("vector", {})


def xep_hang_tu_vector(q, vector_kho, k=None):
    """Nhu xep_hang nhung nhan san vector truy van, khong goi Ollama."""
    diem = [cosine(q, v) for v in vector_kho]
    thu_tu = sorted(range(len(diem)), key=lambda i: -diem[i])
    if k:
        thu_tu = thu_tu[:k]
    return [(i, diem[i]) for i in thu_tu]


def xep_hang(truy_van, vector_kho, mo_hinh=MO_HINH, k=None):
    """Tra ve [(chi_so, diem)] giam dan."""
    q = _chuan_hoa(nhung(truy_van, mo_hinh))
    diem = [cosine(q, v) for v in vector_kho]
    thu_tu = sorted(range(len(diem)), key=lambda i: -diem[i])
    if k:
        thu_tu = thu_tu[:k]
    return [(i, diem[i]) for i in thu_tu]


def kiem():
    """Tu kiem: Ollama song khong, mo hinh co chua, vector bao nhieu chieu."""
    print("Dang goi %s ..." % URL)
    v = nhung("kiem tra ket noi")
    print("OK. Mo hinh %s, vector %d chieu." % (MO_HINH, len(v)))
    from ..kb import build as kb
    kho = kb.nap()
    print("Kho tri thuc: %d doan. Nhung lan dau mat vai phut, sau do doc tu dem."
          % len(kho))
    return 0


if __name__ == "__main__":
    if "--khong-tien-to" in sys.argv:
        DUNG_TIEN_TO = False
    if "--kiem" in sys.argv:
        sys.exit(kiem())
    if "--khong-tien-to" in sys.argv:
        DUNG_TIEN_TO = False
        print("che do: KHONG dung tien to nhiem vu")
    if "--cua-so" in sys.argv:
        i = sys.argv.index("--cua-so")
        split = sys.argv[i + 1] if len(sys.argv) > i + 1 else "dev"
        nhung_cua_so(split)
        sys.exit(0)
    from ..kb import build as kb
    nhung_kho(kb.nap())
    nhung_tactic()
