"""Chan ro ri ten tep (muc 6.7 ke hoach).

Ly do ton tai: moc tam thuong B5 o muc 5.1 dat 35,2% macro CHI bang cach doc
token trong ten tep, trong khi moc hop le manh nhat (B1, tap Event ID) chi dat
13,1%. Nghia la ten tep gan nhu chinh la nhan. Neu mot manh nao cua duong dan
lot vao van ban dua cho mo hinh thi moi con so phia sau deu vo nghia.

Quy tac: khong chuoi nao lay tu duong dan duoc xuat hien trong ban tom tat cua
so, trong prompt, hay trong chi muc vector.
"""
import re
import unicodedata

MA_HIEM = re.compile(r"\b(ID\d{3,}|TA\d{4}|T\d{4}(?:\.\d{3})?)\b", re.IGNORECASE)


def _chuan(s):
    """Ha chu thuong, bo dau, dong nhat dau phan cach va khoang trang."""
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("\\", "/")
    return re.sub(r"\s+", " ", s).strip()


def chuoi_cam(row):
    """Nhung chuoi tuyet doi khong duoc xuat hien trong van ban cua mot cua so.

    row la mot dong cua labels/manifest_*.csv (dict).
    """
    duong_dan = str(row.get("path", ""))
    cam = set()

    if duong_dan:
        cam.add(duong_dan)
        doan = [d for d in duong_dan.replace("\\", "/").split("/") if d]
        cam.update(doan)
        if doan:
            ten = doan[-1]
            cam.add(ten)
            cam.add(re.sub(r"\.(evtx|json|csv|log)$", "", ten, flags=re.IGNORECASE))

    for khoa in ("tactic_folder", "technique_raw", "technique",
                 "technique_parent", "technique_name"):
        gt = str(row.get(khoa, "")).strip()
        if gt:
            cam.add(gt)

    # Bo nhung chuoi qua ngan hoac qua pho bien de khong bao dong gia.
    ra = set()
    for c in cam:
        c = _chuan(c)
        if len(c) >= 4:
            ra.add(c)
    return sorted(ra)


def ma_hiem(row):
    """Cac ma dinh danh chi co trong ten tep hoac nhan: ID33205, TA0001, T1078.001.
    Day la loai ro ri nang nhat vi chung khong bao gio xuat hien tu nhien trong log."""
    nguon = " ".join(str(row.get(k, "")) for k in ("path", "tactic_folder",
                                                    "technique_raw", "technique"))
    return sorted({m.group(0).lower() for m in MA_HIEM.finditer(nguon)})


def tim_ro_ri(van_ban, row, chi_ma_hiem=False):
    """Tra ve danh sach chuoi cam xuat hien trong van_ban. Rong = sach.

    chi_ma_hiem=True chi kiem cac ma dinh danh (ID/T/TA). Dung khi van ban that su
    co the chua cum tu trung voi ten tep (vi du 'failed login'), con ma dinh danh
    thi khong bao gio duoc phep lot.
    """
    vb = _chuan(van_ban)
    nguon = ma_hiem(row) if chi_ma_hiem else chuoi_cam(row)
    return [c for c in nguon if c and c in vb]
