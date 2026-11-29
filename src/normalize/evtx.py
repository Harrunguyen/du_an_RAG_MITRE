# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Lọc các kênh rò rỉ nhãn ra khỏi nội dung nhật ký
    2. Đọc tệp EVTX thành danh sách sự kiện có cấu trúc
    3. Tóm tắt cửa sổ thành văn bản cho mô hình đọc

Ghi chú:
    Chuan hoa log EVTX thanh van ban cho mo hinh doc.

    Rang buoc cung: dau ra KHONG duoc chua bat ky manh nao cua duong dan hay ten tep.
    Ly do o muc 5.1 ke hoach: moc tam thuong doc token ten tep dat 35,2% macro, gap
    gan ba lan moc hop le manh nhat (13,1%). Neu ten tep lot vao day thi moi con so
    phia sau deu vo nghia. Xem src/leak.py va tests/test_no_path_leak.py.

    Phu thuoc: python-evtx (thuan Python, khong can trinh bien dich).
        pip install python-evtx
"""
import re
import xml.etree.ElementTree as ET

NS = "{http://schemas.microsoft.com/win/2004/08/events/event}"
RE_KV = re.compile(r"^([A-Za-z_][A-Za-z0-9_ ]{0,40}):(.*)$")

DAI_GIA_TRI_TOI_DA = 200
SU_KIEN_TOI_DA = 60
KY_TU_TOI_DA = 12000

# Nhung truong khong mang thong tin phan biet, bo cho gon prompt.
BO_QUA = {"Keywords", "Opcode", "Version", "EventRecordID", "Correlation",
          "Execution", "Security", "Qualifiers"}


# --- Loc ro ri nhan nam ngay trong noi dung log -------------------------------
# Phat hien ngay 11/11/2026 khi quet ca 266 cua so: 16 cua so (6,0%) co truong
# RuleName cua Sysmon mang san chu thich "technique_id=T1047,technique_name=..."
# do cau hinh Sysmon sinh ra, va 18 cua so (6,8%) co mot ma ATT&CK nam dau do
# trong noi dung. Day la nhan nam thang trong dau vao. Khong lien quan ten tep,
# nen moc B5 o muc 5.1 khong bat duoc. Phai xoa truoc khi dua cho mo hinh.
RE_MA_ATTCK = re.compile(r"\bT\d{4}(?:\.\d{3})?\b")
RE_CHU_THICH = re.compile(r"technique_(?:id|name)\s*=", re.I)
# Mot so dong lenh trong chinh mau log tro ve kho chua bo du lieu, lo ca quy uoc
# dat ten tep. Phat hien o evtx-0133 ngay 11/11/2026.
RE_KHO_DU_LIEU = re.compile(r"(evtx-to-mitre-attack|mdecrevoisier)", re.I)
DAU_XOA = "[da-xoa-ma-attck]"


# ------------------------------------------------------------------------
# 1. Lọc các kênh rò rỉ nhãn ra khỏi nội dung nhật ký
# ------------------------------------------------------------------------
def loc_ro_ri(s):
    """Xoa moi ma ATT&CK va chu thich RuleName khoi mot gia tri truoc khi dung."""
    s = str(s)
    if RE_CHU_THICH.search(s):
        return "[da-xoa-chu-thich-RuleName-cua-Sysmon]"
    s = RE_KHO_DU_LIEU.sub("[da-xoa-ten-kho-du-lieu]", s)
    return RE_MA_ATTCK.sub(DAU_XOA, s)


# ------------------------------------------------------------------------
# 2. Đọc tệp EVTX thành danh sách sự kiện có cấu trúc
# ------------------------------------------------------------------------
def _mo_evtx():
    try:
        from Evtx.Evtx import Evtx
    except ImportError:  # pragma: no cover
        raise SystemExit("Thieu python-evtx. Chay: pip install python-evtx")
    return Evtx


def _chu(el):
    return (el.text or "").strip() if el is not None else ""


def _cat(s):
    s = loc_ro_ri(s)
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s if len(s) <= DAI_GIA_TRI_TOI_DA else s[:DAI_GIA_TRI_TOI_DA] + "..."


def _phan_tich_eventdata(goc):
    """Tra ve dict truong du lieu. Xu ly ca ba dang hay gap:
    Data co thuoc tinh Name, Data khong ten chua khoi 'khoa:gia tri', va UserData."""
    ra = {}
    ed = goc.find(NS + "EventData")
    if ed is not None:
        khong_ten = 0
        for d in ed.findall(NS + "Data"):
            ten = d.attrib.get("Name")
            gt = _chu(d)
            if not gt:
                continue
            if ten:
                ra[ten] = _cat(gt)
                continue
            # Data khong ten: thu tach thanh cac dong 'khoa:gia tri'
            dong = [l for l in gt.splitlines() if l.strip()]
            cap = [RE_KV.match(l) for l in dong]
            if sum(1 for c in cap if c) >= 3:
                for c in cap:
                    if c and c.group(2).strip():
                        ra[c.group(1).strip()] = _cat(c.group(2))
            else:
                khong_ten += 1
                ra["Data%d" % khong_ten] = _cat(gt)
    ud = goc.find(NS + "UserData")
    if ud is not None:
        for con in ud.iter():
            ten = con.tag.split("}")[-1]
            gt = _chu(con)
            if gt and ten not in ra:
                ra[ten] = _cat(gt)
    return ra


def doc_su_kien(duong_dan, gioi_han=SU_KIEN_TOI_DA):
    """Doc mot tep .evtx, tra ve danh sach su kien da co cau truc.

    Khong dung ten tep vao bat ky truong nao cua ket qua.
    """
    Evtx = _mo_evtx()
    ra = []
    with Evtx(str(duong_dan)) as log:
        for rec in log.records():
            if len(ra) >= gioi_han:
                break
            try:
                goc = ET.fromstring(rec.xml())
            except Exception:
                continue
            he = goc.find(NS + "System")
            if he is None:
                continue
            nha_cc = he.find(NS + "Provider")
            sk = {
                "event_id": _chu(he.find(NS + "EventID")),
                "channel": loc_ro_ri(_chu(he.find(NS + "Channel"))),
                "provider": loc_ro_ri(nha_cc.attrib.get("Name", "")) if nha_cc is not None else "",
                "computer": loc_ro_ri(_chu(he.find(NS + "Computer"))),
                "level": _chu(he.find(NS + "Level")),
                "task": _chu(he.find(NS + "Task")),
                "time": "",
                "data": _phan_tich_eventdata(goc),
            }
            tc = he.find(NS + "TimeCreated")
            if tc is not None:
                sk["time"] = tc.attrib.get("SystemTime", "")
            ra.append(sk)
    return ra


# ------------------------------------------------------------------------
# 3. Tóm tắt cửa sổ thành văn bản cho mô hình đọc
# ------------------------------------------------------------------------
def tom_tat(su_kien, ky_tu_toi_da=KY_TU_TOI_DA):
    """Dung ban tom tat van ban tu danh sach su kien."""
    if not su_kien:
        return "Khong doc duoc su kien nao."

    kenh = sorted({s["channel"] for s in su_kien if s["channel"]})
    nguon = sorted({s["provider"] for s in su_kien if s["provider"]})
    ma = sorted({s["event_id"] for s in su_kien if s["event_id"]})
    may = sorted({s["computer"] for s in su_kien if s["computer"]})
    thoi = sorted(s["time"] for s in su_kien if s["time"])

    dong = ["So su kien: %d" % len(su_kien),
            "Kenh: %s" % ", ".join(kenh[:5]),
            "Nguon: %s" % ", ".join(nguon[:5]),
            "Event ID: %s" % ", ".join(ma[:15]),
            "May: %s" % ", ".join(may[:5])]
    if thoi:
        dong.append("Khoang thoi gian: %s den %s" % (thoi[0], thoi[-1]))
    dong.append("")

    for i, s in enumerate(su_kien, 1):
        dau = "[%d] %s EventID=%s Channel=%s Provider=%s" % (
            i, s["time"] or "?", s["event_id"], s["channel"], s["provider"])
        if s["computer"]:
            dau += " Computer=%s" % s["computer"]
        dong.append(dau)
        for k, v in s["data"].items():
            if k in BO_QUA or not v:
                continue
            dong.append("    %s=%s" % (k, v))
        if sum(len(d) + 1 for d in dong) > ky_tu_toi_da:
            dong.append("... (cat bot, con %d su kien)" % (len(su_kien) - i))
            break

    return "\n".join(dong)


def chuan_hoa(duong_dan_evtx, gioi_han=SU_KIEN_TOI_DA, ky_tu_toi_da=KY_TU_TOI_DA):
    """Doc mot tep .evtx va tra ve van ban dua cho mo hinh."""
    return tom_tat(doc_su_kien(duong_dan_evtx, gioi_han), ky_tu_toi_da)


def tom_tat_gon(su_kien, ky_tu_toi_da=KY_TU_TOI_DA):
    """Ban gon: bo dong tieu de va bo ten kenh/nguon/may, chi giu EventID va
    cac truong du lieu.

    Do ngay 11/11/2026 tren tap dev: do chinh xac truy xuat y HET ban day du
    (hit@8 23,5% / 56,8%) nhung ngan hon 43% (trung vi 1.242 so voi 2.195 ky tu).
    Khong phai cai thien do chinh xac, ma la tiet kiem ngan sach ngu canh — va
    la cach dua phan nhieu thong tin nhat vao 512 token dau cho Cross-encoder.
    """
    dong = []
    for s in su_kien:
        if s["event_id"]:
            dong.append("EventID=%s" % s["event_id"])
        for k, v in s["data"].items():
            if k not in BO_QUA and v:
                dong.append("%s=%s" % (k, v))
        if sum(len(d) + 1 for d in dong) > ky_tu_toi_da:
            break
    return "\n".join(dong)


def chuan_hoa_gon(duong_dan_evtx, gioi_han=SU_KIEN_TOI_DA, ky_tu_toi_da=KY_TU_TOI_DA):
    return tom_tat_gon(doc_su_kien(duong_dan_evtx, gioi_han), ky_tu_toi_da)
