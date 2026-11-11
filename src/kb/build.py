"""Dung kho tri thuc ATT&CK tu ban STIX da ghim.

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


def dung(in_ra=True):
    du_lieu = json.loads(paths.ATTACK_JSON.read_text(encoding="utf-8"))
    idx = attack.nap()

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
        ra.append({
            "ma": ma,
            "ten": muc["ten"],
            "tactics": muc["tactics"],
            "la_sub": "." in ma,
            "cha": ma.split(".")[0],
            "van_ban": doan_van(
                muc,
                (o.get("description") or "").strip(),
                (o.get("x_mitre_detection") or "").strip(),
                o.get("x_mitre_platforms") or [],
                o.get("x_mitre_data_sources") or [],
                ten_tactic),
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


def nap():
    """Doc lai kho da dung. Nem loi neu chua dung."""
    if not DICH.exists():
        raise SystemExit("Chua co %s. Chay: python -m src.kb.build" % DICH)
    with open(DICH, encoding="utf-8") as f:
        return [json.loads(d) for d in f if d.strip()]


if __name__ == "__main__":
    dung()
    sys.exit(0)
