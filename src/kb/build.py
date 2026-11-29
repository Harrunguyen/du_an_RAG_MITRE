# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Gom hướng dẫn phát hiện từ các đối tượng mới của ATT&CK bản 17 trở đi
    2. Ghép mỗi Technique thành một đoạn văn bản liền mạch
    3. Dựng toàn bộ kho tri thức và ghi ra tệp
    4. Đọc lại kho tri thức đã dựng

Ghi chú:
    Dung kho tri thuc ATT&CK tu ban STIX da ghim.

    Moi Technique con hieu luc thanh mot doan van ban. Doan nay la thu ma khau truy
    xuat doi chieu voi log, va la bang chung dua vao prompt.

        python -m src.kb.build

    Ghi ra data/kb/attack_passages.jsonl (mot JSON moi dong). Thu muc data/ nam
    trong .gitignore vi day la du lieu dan xuat: dung lai luc nao cung duoc tu ban
    STIX da ghim.
"""
import json
import sys

from .. import attack, paths

DICH = paths.DATA / "kb" / "attack_passages.jsonl"
DICH_TACTIC = paths.DATA / "kb" / "attack_tactics.jsonl"


PHAT_HIEN_TOI_DA = 2500


# ------------------------------------------------------------------------
# 1. Gom hướng dẫn phát hiện từ các đối tượng mới của ATT&CK bản 17 trở đi
# ------------------------------------------------------------------------
def gom_phat_hien(du_lieu):
    """Gom huong dan phat hien cho tung Technique.

    ATT&CK tu ban 17 tro di da chuyen phan phat hien ra khoi attack-pattern:
    x_mitre_detection nay RONG o ca 867 attack-pattern. Thay vao do co
    x-mitre-detection-strategy (708 doi tuong, noi toi Technique qua quan he
    'detects') va x-mitre-analytic (1773 doi tuong, mo ta cu the cach phat hien,
    kem x_mitre_log_source_references ghi ro kenh log).

    Day chinh la phan van ban co tu vung gan log nhat, nen bo qua no la bo qua
    tin hieu tot nhat cho khau truy xuat.
    """
    an = {o["id"]: o for o in du_lieu["objects"] if o.get("type") == "x-mitre-analytic"}
    ds = {o["id"]: o for o in du_lieu["objects"]
          if o.get("type") == "x-mitre-detection-strategy"}
    ra = {}
    for o in du_lieu["objects"]:
        if (o.get("type") != "relationship"
                or o.get("relationship_type") != "detects"
                or o["source_ref"] not in ds):
            continue
        chien_luoc = ds[o["source_ref"]]
        phan = ra.setdefault(o["target_ref"], {"ten": [], "mo_ta": [], "nguon": []})
        if chien_luoc.get("name"):
            phan["ten"].append(chien_luoc["name"])
        for ref in chien_luoc.get("x_mitre_analytic_refs") or []:
            a = an.get(ref)
            if not a:
                continue
            if a.get("description"):
                phan["mo_ta"].append(a["description"].strip())
            for ls in a.get("x_mitre_log_source_references") or []:
                ten = ls.get("name") or ""
                kenh = ls.get("channel") or ""
                if ten:
                    phan["nguon"].append("%s %s" % (ten, kenh) if kenh else ten)
    return ra


def _ghep_phat_hien(phan):
    if not phan:
        return ""
    manh = []
    if phan["ten"]:
        manh.append(" ".join(dict.fromkeys(phan["ten"])))
    nguon = list(dict.fromkeys(phan["nguon"]))
    if nguon:
        manh.append("Nguon log: %s" % "; ".join(nguon[:12]))
    if phan["mo_ta"]:
        manh.append(" ".join(dict.fromkeys(phan["mo_ta"])))
    s = " ".join(manh)
    return s[:PHAT_HIEN_TOI_DA]


# ------------------------------------------------------------------------
# 2. Ghép mỗi Technique thành một đoạn văn bản liền mạch
# ------------------------------------------------------------------------
def doan_van(muc, mo_ta, phat_hien, nen_tang, nguon_du_lieu, ten_tactic):
    """Ghep mot Technique thanh mot doan van ban lien mach."""
    phan = ["%s: %s" % (muc["ma"], muc["ten"])]
    if muc["tactics"]:
        ten = ", ".join("%s (%s)" % (t, ten_tactic.get(t, "")) for t in muc["tactics"])
        phan.append("Tactic: %s" % ten)
    if nen_tang:
        phan.append("Nen tang: %s" % ", ".join(nen_tang))
    if nguon_du_lieu:
        phan.append("Nguon du lieu: %s" % ", ".join(nguon_du_lieu[:8]))
    if mo_ta:
        phan.append("Mo ta: %s" % mo_ta)
    if phat_hien:
        phan.append("Phat hien: %s" % phat_hien)
    return "\n".join(phan)


# ------------------------------------------------------------------------
# 3. Dựng toàn bộ kho tri thức và ghi ra tệp
# ------------------------------------------------------------------------
def dung(in_ra=True, co_phat_hien=True):
    du_lieu = json.loads(paths.ATTACK_JSON.read_text(encoding="utf-8"))
    idx = attack.nap()
    pht = gom_phat_hien(du_lieu) if co_phat_hien else {}

    # ten day du cua tung Tactic, de doan van doc duoc
    ten_tactic = {}
    for o in du_lieu["objects"]:
        if o.get("type") == "x-mitre-tactic":
            for ref in o.get("external_references", []):
                if ref.get("source_name") == "mitre-attack":
                    ten_tactic[ref["external_id"]] = o.get("name", "")

    theo_stix = {}
    for o in du_lieu["objects"]:
        if o.get("type") == "attack-pattern":
            theo_stix[o["id"]] = o

    ra = []
    for ma, muc in sorted(idx["tech"].items()):
        if muc["revoked"] or muc["deprecated"]:
            continue
        o = theo_stix.get(muc["stix_id"], {})
        mo_ta = (o.get("description") or "").strip()
        phat_hien = _ghep_phat_hien(pht.get(muc["stix_id"]))
        ra.append({
            "ma": ma,
            "ten": muc["ten"],
            "tactics": muc["tactics"],
            "la_sub": "." in ma,
            "cha": ma.split(".")[0],
            # van_ban la thu khau TRUY XUAT doi chieu voi log. Giu nguyen tung
            # byte de moi so lieu truy xuat da do o muc 5.x van tai lap duoc.
            "van_ban": doan_van(
                muc,
                mo_ta,
                phat_hien,
                o.get("x_mitre_platforms") or [],
                o.get("x_mitre_data_sources") or [],
                ten_tactic),
            # Hai truong duoi la PHAN RA cua van_ban, them 13/11/2026 de khau
            # SINH chon duoc dua phan nao vao prompt. Khong he doi van_ban.
            "mo_ta": mo_ta,
            "phat_hien": phat_hien,
        })

    DICH.parent.mkdir(parents=True, exist_ok=True)
    with open(DICH, "w", encoding="utf-8") as f:
        for d in ra:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")

    if in_ra:
        dai = sorted(len(d["van_ban"]) for d in ra)
        print("Da ghi %d Technique vao %s" % (len(ra), DICH))
        print("  trong do %d sub-technique" % sum(1 for d in ra if d["la_sub"]))
        print("  do dai doan: trung vi %d, nho nhat %d, lon nhat %d ky tu"
              % (dai[len(dai) // 2], dai[0], dai[-1]))
        co = sum(1 for d in ra if "Phat hien:" in d["van_ban"])
        print("  co phan Phat hien: %d/%d doan" % (co, len(ra)))
    dung_tactic(ra, du_lieu, ten_tactic, in_ra)
    return ra


def dung_tactic(ra_technique, du_lieu, ten_tactic, in_ra=True):
    """Moi Tactic mot doan: ten, mo ta, va ten cac Technique thuoc no.

    Dung cho che do truy xuat phan cap: buoc dau chon n_tactics Tactic, buoc sau
    chi do trong so Technique thuoc cac Tactic do.
    """
    mo_ta = {}
    for o in du_lieu["objects"]:
        if o.get("type") == "x-mitre-tactic":
            for ref in o.get("external_references", []):
                if ref.get("source_name") == "mitre-attack":
                    mo_ta[ref["external_id"]] = (o.get("description") or "").strip()

    thuoc = {}
    for d in ra_technique:
        for t in d["tactics"]:
            thuoc.setdefault(t, []).append(d["ten"])

    ra = []
    for ta in sorted(mo_ta):
        ten = ten_tactic.get(ta, "")
        phan = ["%s: %s" % (ta, ten)]
        if mo_ta[ta]:
            phan.append("Mo ta: %s" % mo_ta[ta])
        if thuoc.get(ta):
            phan.append("Ky thuat thuoc Tactic nay: %s" % ", ".join(sorted(thuoc[ta])))
        ra.append({"ma": ta, "ten": ten, "van_ban": "\n".join(phan),
                   "so_technique": len(thuoc.get(ta, []))})

    DICH_TACTIC.parent.mkdir(parents=True, exist_ok=True)
    with open(DICH_TACTIC, "w", encoding="utf-8") as f:
        for d in ra:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    if in_ra:
        print("Da ghi %d Tactic vao %s" % (len(ra), DICH_TACTIC))
    return ra


def nap_tactic():
    if not DICH_TACTIC.exists():
        raise SystemExit("Chua co %s. Chay: python -m src.kb.build" % DICH_TACTIC)
    with open(DICH_TACTIC, encoding="utf-8") as f:
        return [json.loads(d) for d in f if d.strip()]


# ------------------------------------------------------------------------
# 4. Đọc lại kho tri thức đã dựng
# ------------------------------------------------------------------------
def nap():
    """Doc lai kho da dung. Nem loi neu chua dung."""
    if not DICH.exists():
        raise SystemExit("Chua co %s. Chay: python -m src.kb.build" % DICH)
    with open(DICH, encoding="utf-8") as f:
        return [json.loads(d) for d in f if d.strip()]


if __name__ == "__main__":
    dung(co_phat_hien="--khong-phat-hien" not in sys.argv)
    sys.exit(0)
