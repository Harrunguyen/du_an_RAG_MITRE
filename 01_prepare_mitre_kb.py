# PATCH_IMPROVEMENT_2_APPLIED
import json
import os
import requests

MITRE_STIX_URL = "https://raw.githubusercontent.com/mitre/cti/master/enterprise-attack/enterprise-attack.json"
OUTPUT_DIR = "knowledge_base"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "mitre_knowledge_base.json")

DESC_MAXLEN_TACTIC = 500
DESC_MAXLEN_TECHNIQUE = 800


def download_stix_bundle(url: str) -> dict:
    print(f"[*] Dang tai MITRE ATT&CK STIX tu: {url}")
    resp = requests.get(url, timeout=120)
    resp.raise_for_status()
    print(f"[+] Tai thanh cong, dung luong: {len(resp.content) / 1e6:.1f} MB")
    return resp.json()


def truncate_description(text: str, max_len: int) -> str:
    """GD4 - Bien phap 2: ban goc lay 'first_line = text.split(chr(10))[0]'
    TRUOC roi moi cat theo max_len, nen cac tu khoa phan biet quan trong
    (HTTP, HTTPS, port 80/443, "blend in with existing traffic") nam o
    cac dong/doan sau bi mat vinh vien du max_len lon bao nhieu.
    Fix: GOP TOAN BO cac dong thanh 1 chuoi lien tuc TRUOC, roi moi cat
    theo max_len - giu nguyen logic cat tai dau cau gan nhat cua ban goc."""
    normalized = " ".join((text or "").split())
    if len(normalized) <= max_len:
        return normalized
    cut = normalized[:max_len]
    last_period = cut.rfind(". ")
    if last_period > max_len * 0.5:
        return cut[: last_period + 1]
    return cut.rsplit(" ", 1)[0] + "..."
def get_external_id(obj: dict) -> str | None:
    return next(
        (r["external_id"] for r in obj.get("external_references", [])
         if r.get("source_name") == "mitre-attack"),
        None,
    )


def build_hierarchical_kb(bundle: dict) -> dict:
    objects = bundle.get("objects", [])

    tactics = {}
    techniques = {}
    mitigations = {}
    mitigates_rel = []
    subtechnique_rel = []

    for obj in objects:
        obj_type = obj.get("type")

        if obj.get("revoked") or obj.get("x_mitre_deprecated"):
            continue

        if obj_type == "x-mitre-tactic":
            shortname = obj.get("x_mitre_shortname")
            tactics[shortname] = {
                "tactic_id": get_external_id(obj),
                "name": obj.get("name"),
                "description": truncate_description(obj.get("description", ""), DESC_MAXLEN_TACTIC),
                "shortname": shortname,
                "techniques": [],
            }

        elif obj_type == "attack-pattern":
            technique_id = get_external_id(obj)
            if not technique_id:
                continue
            phase_names = [
                p["phase_name"] for p in obj.get("kill_chain_phases", [])
                if p.get("kill_chain_name") == "mitre-attack"
            ]
            techniques[obj["id"]] = {
                "technique_id": technique_id,
                "name": obj.get("name"),
                "description": truncate_description(obj.get("description", ""), DESC_MAXLEN_TECHNIQUE),
                "tactics": phase_names,
                "platforms": obj.get("x_mitre_platforms", []),
                "is_subtechnique": obj.get("x_mitre_is_subtechnique", False),
                "parent_technique_id": None,
                "sub_techniques": [],
                "mitigations": [],
            }

        elif obj_type == "course-of-action":
            mitigation_id = get_external_id(obj)
            if mitigation_id:
                mitigations[obj["id"]] = {
                    "mitigation_id": mitigation_id,
                    "name": obj.get("name"),
                    "description": truncate_description(obj.get("description", ""), DESC_MAXLEN_TACTIC),
                }

        elif obj_type == "relationship":
            rel_type = obj.get("relationship_type")
            if rel_type == "mitigates":
                mitigates_rel.append((obj.get("source_ref"), obj.get("target_ref")))
            elif rel_type == "subtechnique-of":
                subtechnique_rel.append((obj.get("source_ref"), obj.get("target_ref")))

    for mitigation_ref, technique_ref in mitigates_rel:
        if mitigation_ref in mitigations and technique_ref in techniques:
            m = mitigations[mitigation_ref]
            techniques[technique_ref]["mitigations"].append({
                "mitigation_id": m["mitigation_id"],
                "name": m["name"],
            })

    for child_ref, parent_ref in subtechnique_rel:
        if child_ref in techniques and parent_ref in techniques:
            parent_technique_id = techniques[parent_ref]["technique_id"]
            techniques[child_ref]["parent_technique_id"] = parent_technique_id
            techniques[parent_ref]["sub_techniques"].append({
                "technique_id": techniques[child_ref]["technique_id"],
                "name": techniques[child_ref]["name"],
            })

    for tech in techniques.values():
        if tech["is_subtechnique"]:
            continue
        for phase in tech["tactics"]:
            if phase in tactics:
                tactics[phase]["techniques"].append({
                    "technique_id": tech["technique_id"],
                    "name": tech["name"],
                })

    return {
        "tactics": list(tactics.values()),
        "techniques": list(techniques.values()),
    }


def print_summary(kb: dict) -> None:
    techniques = kb["techniques"]
    n_parent = sum(1 for t in techniques if not t["is_subtechnique"])
    n_sub = sum(1 for t in techniques if t["is_subtechnique"])
    print(f"[+] Da xu ly {len(kb['tactics'])} Tactic")
    print(f"[+] Da xu ly {len(techniques)} Technique tong cong:")
    print(f"      - {n_parent} Technique cap 1 (Cha)")
    print(f"      - {n_sub} Sub-technique (Con)")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    bundle = download_stix_bundle(MITRE_STIX_URL)
    kb = build_hierarchical_kb(bundle)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(kb, f, ensure_ascii=False, indent=2)

    print_summary(kb)
    print(f"[+] File dau ra: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()