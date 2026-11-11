"""Dung prompt co bang chung tu cac Technique da truy xuat.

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


def _mo_ta_ung_vien(muc, dai=DAI_UNG_VIEN):
    """Mot dong gon cho moi ung vien: ma, ten, Tactic, va dau mo ta."""
    dau = " ".join(muc["van_ban"].split())[:dai]
    return "%s | %s | Tactics: %s\n  %s" % (
        muc["ma"], muc["ten"], ", ".join(muc["tactics"]) or "-", dau)


def dung(van_ban_cua_so, ung_vien, kho_theo_ma, gon=False):
    """Tra ve danh sach tin nhan cho Ollama.

    ung_vien: danh sach ma Technique (rong = cau hinh A, khong RAG).
    gon=True cat ngan phan mo ta ung vien. Dung de do danh doi giua do dai prompt
    va chat luong tra loi; chua biet no anh huong the nao nen phai do, khong doan.
    """
    dai = DAI_UNG_VIEN_GON if gon else DAI_UNG_VIEN
    phan = ["LOG:", van_ban_cua_so, ""]
    if ung_vien:
        phan.append("CANDIDATES:")
        for ma in ung_vien:
            muc = kho_theo_ma.get(ma)
            if muc:
                phan.append(_mo_ta_ung_vien(muc, dai))
        phan.append("")
        phan.append(HUONG_DAN_CO_UNG_VIEN)
    else:
        phan.append(HUONG_DAN_KHONG_UNG_VIEN)
    return [{"role": "system", "content": HE_THONG},
            {"role": "user", "content": "\n".join(phan)}]
