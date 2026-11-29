# -*- coding: utf-8 -*-
"""
Dự án công nghệ thông tin
Trường Đại học Tôn Đức Thắng

Được làm ra với:
    Nguyễn Thanh Phú - 52300238
    Đặng Lâm Anh Vũ  - 52300270
Giảng viên hướng dẫn: PGS.TS Trương Đình Tú

File này tạo ra để:
    1. Đọc bản ATT&CK STIX đã ghim theo mã băm sha256
    2. Dựng chỉ mục tra cứu Technique và Tactic
    3. Loại các Technique đã thu hồi hoặc đã ngừng dùng

Ghi chú:
    Doc ban ATT&CK STIX da ghim va dung chi muc tra cuu.

    Gold Tactic LAY TU DAY, khong lay tu ten thu muc. Ly do o muc 4.3: 49 trong 266
    cua so cua bo EVTX co Tactic thu muc khong con hop le o ban 20.1.
"""
import hashlib
import json
import re

from . import paths

RE_MA = re.compile(r"^T\d{4}(\.\d{3})?$")


def sha256_file(duong_dan, khoi=1 << 20):
    h = hashlib.sha256()
    with open(duong_dan, "rb") as f:
        while True:
            b = f.read(khoi)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def sha256_da_ghim():
    for dong in paths.ATTACK_VERSION.read_text(encoding="utf-8").splitlines():
        if dong.startswith("sha256:"):
            return dong.split(":", 1)[1].strip()
    raise ValueError("Khong tim thay dong sha256 trong %s" % paths.ATTACK_VERSION)


def kiem_sha256():
    """Doi chieu file STIX tren dia voi hash da ghim. Nem loi neu lech."""
    if not paths.ATTACK_JSON.exists():
        raise FileNotFoundError(
            "Chua co %s. Chay: python -m src.kb.fetch_attack" % paths.ATTACK_JSON)
    thuc = sha256_file(paths.ATTACK_JSON)
    ghim = sha256_da_ghim()
    if thuc != ghim:
        raise ValueError(
            "File STIX khong khop ban da ghim.\n  tren dia: %s\n  da ghim : %s\n"
            "Tai lai bang: python -m src.kb.fetch_attack" % (thuc, ghim))
    return True


_CACHE = {}


def nap():
    """Tra ve dict: {'tech': {ma: {...}}, 'revoked_by': {stix_id: stix_id},
    'tactic_ten': {shortname: TA....}}.

    Moi muc 'tech' co: ma, ten, tactics (danh sach TA....), revoked, deprecated.
    """
    if "idx" in _CACHE:
        return _CACHE["idx"]
    kiem_sha256()
    du_lieu = json.loads(paths.ATTACK_JSON.read_text(encoding="utf-8"))

    short2ta = {}
    for o in du_lieu["objects"]:
        if o.get("type") == "x-mitre-tactic":
            for ref in o.get("external_references", []):
                if ref.get("source_name") == "mitre-attack":
                    short2ta[o["x_mitre_shortname"]] = ref["external_id"]

    revoked_by = {}
    for o in du_lieu["objects"]:
        if o.get("type") == "relationship" and o.get("relationship_type") == "revoked-by":
            revoked_by[o["source_ref"]] = o["target_ref"]

    tech = {}
    theo_stix = {}
    for o in du_lieu["objects"]:
        if o.get("type") != "attack-pattern":
            continue
        ma = None
        for ref in o.get("external_references", []):
            if ref.get("source_name") == "mitre-attack":
                ma = ref.get("external_id")
        if not ma:
            continue
        muc = {
            "ma": ma,
            "ten": o.get("name"),
            "tactics": [short2ta[p["phase_name"]] for p in o.get("kill_chain_phases", [])
                        if p.get("kill_chain_name") == "mitre-attack"
                        and p.get("phase_name") in short2ta],
            "revoked": bool(o.get("revoked")),
            "deprecated": bool(o.get("x_mitre_deprecated")),
            "stix_id": o["id"],
        }
        tech[ma] = muc
        theo_stix[o["id"]] = muc

    _CACHE["idx"] = {"tech": tech, "revoked_by": revoked_by,
                     "theo_stix": theo_stix, "tactic_ten": short2ta}
    return _CACHE["idx"]


def tactic_hop_le(ma):
    """Danh sach Tactic hop le cua mot Technique theo ban da ghim. Rong neu khong co."""
    idx = nap()
    muc = idx["tech"].get(ma)
    return list(muc["tactics"]) if muc else []
