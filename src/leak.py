# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Dựng danh sách chuỗi cấm suy ra từ đường dẫn tệp
    2. Dò rò rỉ nhãn trong văn bản đã chuẩn hoá
    3. Đếm và báo cáo tên Technique xuất hiện nguyên văn

Ghi chú:
    Chan ro ri ten tep (muc 6.7 ke hoach).

    Ly do ton tai: moc tam thuong B5 o muc 5.1 dat 35,2% macro CHI bang cach doc
    token trong ten tep, trong khi moc hop le manh nhat (B1, tap Event ID) chi dat
    13,1%. Nghia la ten tep gan nhu chinh la nhan. Neu mot manh nao cua duong dan
    lot vao van ban dua cho mo hinh thi moi con so phia sau deu vo nghia.

    Quy tac: khong chuoi nao lay tu duong dan duoc xuat hien trong ban tom tat cua
    so, trong prompt, hay trong chi muc vector.
"""
import re
import unicodedata

# CO Y khong chan ID<so>: do la Windows Event ID, la noi dung log hop le va la
# dac trung cua moc tam thuong B1 (13,1% macro). Chan no la chan nham tin hieu that.
MA_HIEM = re.compile(r"\b(TA\d{4}|T\d{4}(?:\.\d{3})?)\b", re.IGNORECASE)

# Ten kho chua bo du lieu. Xuat hien trong mot so dong lenh cua chinh mau log,
# nen phai coi nhu mot manh duong dan.
TEN_BO_DU_LIEU = ("evtx-to-mitre-attack", "mdecrevoisier")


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

    # CO Y khong dua technique_name vao day. Nhieu ten Technique la tu tieng Anh
    # thong thuong xuat hien hop phap trong log: "PowerShell", "Proxy",
    # "Windows Management Instrumentation". Chan chung se pha chinh tin hieu that.
    # Ten Technique duoc theo doi rieng bang ten_ky_thuat_xuat_hien(), bao cao chu
    # khong bao loi. Cac ma dinh danh thi xu ly o ma_hiem(), co ranh tu.

    cam.update(TEN_BO_DU_LIEU)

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


def ten_ky_thuat_xuat_hien(van_ban, row):
    """Ten Technique co xuat hien nguyen van trong van ban khong.

    KHONG phai loi. Day la thuoc tinh cua bo du lieu: log cua PowerShell thi co
    chu PowerShell. Nhung no la mot duong tat ma moc tam thuong khai thac duoc,
    nen phai dem va bao cao o chuong phan tich.
    """
    ten = _chuan(row.get("technique_name", ""))
    return bool(ten) and len(ten) >= 4 and ten in _chuan(van_ban)


def tim_ro_ri(van_ban, row, chi_ma_hiem=False):
    """Tra ve danh sach chuoi cam xuat hien trong van_ban. Rong = sach.

    Hai loai duoc kiem:
      - chuoi lay tu duong dan va ten tep: doi chieu dang chuoi con;
      - ma dinh danh (ID33205, T1078.001, TA0001): doi chieu CO RANH TU, de
        't1003' khong khop nham ben trong mot chuoi so hay GUID.

    chi_ma_hiem=True thi chi kiem loai thu hai.
    """
    vb = _chuan(van_ban)
    ra = []
    if not chi_ma_hiem:
        ra += [c for c in chuoi_cam(row) if c and c in vb]
    for m in ma_hiem(row):
        if re.search(r"(?<![0-9a-z])%s(?![0-9a-z])" % re.escape(m), vb):
            ra.append(m)
    return sorted(set(ra))
