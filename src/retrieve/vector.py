"""Truy xuat theo vector, nhung qua Ollama (nomic-embed-text).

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
DEM = paths.DATA / "kb" / "vector_kho.json"
HET_GIO = 120


def _goi(duong, du_lieu):
    yc = urllib.request.Request(
        URL + duong, data=json.dumps(du_lieu).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(yc, timeout=HET_GIO) as r:
        return json.loads(r.read().decode("utf-8"))


def nhung(van_ban, mo_hinh=MO_HINH):
    """Nhung mot chuoi thanh vector. Tra ve danh sach so thuc."""
    try:
        d = _goi("/api/embed", {"model": mo_hinh, "input": van_ban})
        if "embeddings" in d:
            return d["embeddings"][0]
        if "embedding" in d:
            return d["embedding"]
    except urllib.error.HTTPError:
        pass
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
    van = "|".join(d["ma"] for d in kho) + "||" + mo_hinh
    return hashlib.sha256(van.encode()).hexdigest()


def nhung_kho(kho, mo_hinh=MO_HINH, dung_dem=True, in_ra=True):
    """Nhung toan bo kho tri thuc, co dem. Tra ve danh sach vector da chuan hoa."""
    khoa = _khoa(kho, mo_hinh)
    if dung_dem and DEM.exists():
        d = json.loads(DEM.read_text(encoding="utf-8"))
        if d.get("khoa") == khoa:
            if in_ra:
                print("doc %d vector tu dem" % len(d["vector"]))
            return d["vector"]

    ra = []
    for i, muc in enumerate(kho, 1):
        ra.append(_chuan_hoa(nhung(muc["van_ban"], mo_hinh)))
        if in_ra and i % 50 == 0:
            print("  da nhung %d/%d doan" % (i, len(kho)), flush=True)
    DEM.parent.mkdir(parents=True, exist_ok=True)
    DEM.write_text(json.dumps({"khoa": khoa, "mo_hinh": mo_hinh, "vector": ra}),
                   encoding="utf-8")
    if in_ra:
        print("da nhung %d doan, luu vao %s" % (len(ra), DEM))
    return ra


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
    if "--kiem" in sys.argv:
        sys.exit(kiem())
    from ..kb import build as kb
    nhung_kho(kb.nap())
