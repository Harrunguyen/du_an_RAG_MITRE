# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Dựng dòng mô tả cho mỗi ứng viên, có ba kiểu để so sánh
    2. Ghép nhật ký, danh sách ứng viên và hướng dẫn thành prompt hoàn chỉnh

Ghi chú:
    Dung prompt co bang chung tu cac Technique da truy xuat.

    Prompt viet bang tieng Anh co chu dich: kho tri thuc ATT&CK, ten Technique va
    ten truong log deu la tieng Anh, nen hoi bang tieng Anh giam mot buoc dich va
    tranh loi dich ten ky thuat. Day la chi tiet ky thuat ben trong, khong lien quan
    ngon ngu cua bao cao.
"""
HE_THONG = (
    "You are a SOC analyst mapping Windows event log evidence to MITRE ATT&CK "
    "techniques. You answer only with JSON. You never invent a technique ID."
)

HUONG_DAN_CO_UNG_VIEN = (
    "Choose the technique(s) from the CANDIDATES list that the LOG best supports.\n"
    "Rules:\n"
    "- Every ID you output MUST appear verbatim in CANDIDATES. Do not output any "
    "other ID, even if you believe it is correct.\n"
    "- Give at most ONE short quote (under 120 characters) as evidence.\n"
    "- If no candidate is supported, return an empty techniques list.\n"
    "Answer with JSON only, no prose, in this shape:\n"
    '{"techniques": ["T1234"], "evidence": ["<exact log line>"], '
    '"confidence": "low|medium|high"}'
)

HUONG_DAN_KHONG_UNG_VIEN = (
    "Name the MITRE ATT&CK technique(s) the LOG best supports, from your own "
    "knowledge.\n"
    "Rules:\n"
    "- Use canonical ATT&CK IDs such as T1059 or T1059.001.\n"
    "- Give at most ONE short quote (under 120 characters) as evidence.\n"
    "Answer with JSON only, no prose, in this shape:\n"
    '{"techniques": ["T1234"], "evidence": ["<exact log line>"], '
    '"confidence": "low|medium|high"}'
)

DAI_UNG_VIEN = 700
DAI_UNG_VIEN_GON = 300

# Hai cach dung dong mo ta cho moi ung vien:
#   "mo_ta"     — phan dau cua van_ban. Cach cu, giu lai de A/B/B20/B50/C/C0
#                 tai lap duoc tung byte.
#   "phat_hien" — uu tien phan Phat hien: ten chien luoc, kenh log, ten truong.
#   "ca_hai"    — ca hai phan, va bo han phan tien to trung lap.
KIEU_UNG_VIEN = ("mo_ta", "phat_hien", "ca_hai")

# Han muc rieng cho kieu "ca_hai". Rong hon 300 vi do ngay 13/11/2026 cho thay
# prompt hien chi dung ~2.155 trong 8.192 token, con thua khoang 6.000 token;
# muc 300 chua tung duoc do (xem docstring cua dung() ben duoi) nen khong co can
# cu nao buoc phai giu no. Voi 20 ung vien, 550 ky tu moi ung vien dua prompt
# len khoang 3.200 token — van con xa tran num_ctx.
DAI_UNG_VIEN_CA_HAI = 550
# Ty le chia ngan sach giua Mo ta va Phat hien. Ben nao khong dung het thi ben
# kia duoc lay phan con lai, de khong bo trong ngan sach.
TY_LE_MO_TA = 0.45


# ------------------------------------------------------------------------
# 1. Dựng dòng mô tả cho mỗi ứng viên, có ba kiểu để so sánh
# ------------------------------------------------------------------------
def _mo_ta_ung_vien(muc, dai=DAI_UNG_VIEN):
    """Mot dong gon cho moi ung vien: ma, ten, Tactic, va dau mo ta."""
    dau = " ".join(muc["van_ban"].split())[:dai]
    return "%s | %s | Tactics: %s\n  %s" % (
        muc["ma"], muc["ten"], ", ".join(muc["tactics"]) or "-", dau)


def _mo_ta_ung_vien_phat_hien(muc, dai=DAI_UNG_VIEN):
    """Dong gon cho moi ung vien, uu tien van ban co tu vung log.

    Can cu, do ngay 13/11/2026: voi muc cat 300 ky tu dang dung thuc te
    (run.py goi gon=True), 706/706 doan deu MAT HAN phan "Phat hien:" — phan
    duy nhat chua Event ID, ten kenh va ten truong log. Vi tri bat dau phan do
    co trung vi 1393 ky tu, con muc cat la 300.

    Ngan sach 300 ky tu hien tieu gan het vao ba thu khong giup phan biet:
      - ma va ten Technique: da nam o dong dau cua chinh dong nay;
      - Tactic: cung da nam o dong dau;
      - danh sach nen tang: gan nhu giong nhau giua cac Technique.
    Vi du T1098 va T1136 — hai Technique bi lan trong 3 cua so sai o tap test —
    phan mo ta mo hinh doc duoc chi con khoang 95 ky tu van xuoi khai quat, va
    khong chua mot ten truong log nao.

    Ham nay bo ba thu tren, danh ca ngan sach cho phan Phat hien, va chi quay ve
    Mo ta khi Technique khong co huong dan phat hien. Do dai prompt khong doi
    nen do tre khong doi — day la danh doi noi dung, khong phai danh doi toc do.
    """
    than = (muc.get("phat_hien") or "").strip() or (muc.get("mo_ta") or "").strip()
    than = " ".join(than.split())[:dai]
    return "%s | %s | Tactics: %s\n  %s" % (
        muc["ma"], muc["ten"], ", ".join(muc["tactics"]) or "-", than)


def _mo_ta_ung_vien_ca_hai(muc, dai=DAI_UNG_VIEN_CA_HAI):
    """Dong gon cho moi ung vien: ca Mo ta ca Phat hien, khong co tien to thua.

    Day la cach duoc chon sau khi do ca hai phuong an hep hon:
      - kieu "mo_ta" (cach cu) cat mat phan Phat hien o 706/706 Technique;
      - kieu "phat_hien" vap van de nguoc lai: tren tap dev no LAY MAT phan Mo ta
        cua 13 trong 23 cua so dang tra loi dung, va 5 trong so do co mot ung
        vien SAI co Event ID trung log manh hon ca nhan vang, nen rui ro lat
        nguoc la thuc.
    Ham nay khong phai chon mot trong hai. No bo phan tien to — ma, ten va Tactic
    da nam o dong dau cua chinh dong nay, con danh sach nen tang thi gan nhu giong
    nhau giua cac Technique — roi chia ngan sach cho ca hai phan.
    """
    mo = " ".join((muc.get("mo_ta") or "").split())
    ph = " ".join((muc.get("phat_hien") or "").split())
    n_mo = int(dai * TY_LE_MO_TA)
    n_ph = dai - n_mo
    if len(mo) < n_mo:            # Mo ta ngan thi nhuong phan du cho Phat hien
        n_ph = dai - len(mo)
    elif len(ph) < n_ph:          # va nguoc lai
        n_mo = dai - len(ph)
    than = []
    if mo:
        than.append("Mo ta: " + mo[:n_mo])
    if ph:
        than.append("Phat hien: " + ph[:n_ph])
    return "%s | %s | Tactics: %s\n  %s" % (
        muc["ma"], muc["ten"], ", ".join(muc["tactics"]) or "-", " ".join(than))


VE_UNG_VIEN = {
    "mo_ta": _mo_ta_ung_vien,
    "phat_hien": _mo_ta_ung_vien_phat_hien,
    "ca_hai": _mo_ta_ung_vien_ca_hai,
}


# ------------------------------------------------------------------------
# 2. Ghép nhật ký, danh sách ứng viên và hướng dẫn thành prompt hoàn chỉnh
# ------------------------------------------------------------------------
def dung(van_ban_cua_so, ung_vien, kho_theo_ma, gon=False, kieu="mo_ta", dai=None):
    """Tra ve danh sach tin nhan cho Ollama.

    ung_vien: danh sach ma Technique (rong = cau hinh A, khong RAG).
    gon=True cat ngan phan mo ta ung vien. Dung de do danh doi giua do dai prompt
    va chat luong tra loi; chua biet no anh huong the nao nen phai do, khong doan.
    """
    if kieu not in KIEU_UNG_VIEN:
        raise ValueError("kieu phai thuoc %s, nhan duoc %r" % (KIEU_UNG_VIEN, kieu))
    if dai is None:
        dai = (DAI_UNG_VIEN_CA_HAI if kieu == "ca_hai"
               else (DAI_UNG_VIEN_GON if gon else DAI_UNG_VIEN))
    ve = VE_UNG_VIEN[kieu]
    phan = ["LOG:", van_ban_cua_so, ""]
    if ung_vien:
        if kieu in ("phat_hien", "ca_hai"):
            mau = kho_theo_ma.get(ung_vien[0]) or {}
            if "phat_hien" not in mau:
                raise SystemExit(
                    "Kho tri thuc chua co truong 'phat_hien'. Dung lai bang:\n"
                    "    python -m src.kb.build")
        phan.append("CANDIDATES:")
        for ma in ung_vien:
            muc = kho_theo_ma.get(ma)
            if muc:
                phan.append(ve(muc, dai))
        phan.append("")
        phan.append(HUONG_DAN_CO_UNG_VIEN)
    else:
        phan.append(HUONG_DAN_KHONG_UNG_VIEN)
    return [{"role": "system", "content": HE_THONG},
            {"role": "user", "content": "\n".join(phan)}]
