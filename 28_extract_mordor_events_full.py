# -*- coding: utf-8 -*-
"""
28_extract_mordor_events_full.py
--------------------------------------------------------------------
CHI DOC, KHONG SUA GI CA.

In DAY DU (khong cat bot) noi dung 3 su kien dau tien cua MOI dataset
trong knowledge_base/mordor_validation_set.json, cung danh sach TAT CA
cac truong (key) xuat hien trong tung dataset - de chon duoc su kien
tieu bieu nhat (co CommandLine/Image/ScriptBlockText cho T1059, co
dau hieu payload cho T1190, co LogonType/Status cho T1110) khi viet
5 vi du log tu nhien cho demo Streamlit.

Cach chay:
    python 28_extract_mordor_events_full.py > mordor_full_dump.txt

(Chay xong mo file mordor_full_dump.txt de xem, hoac dan truc tiep
tu console cung duoc - co the se kha dai)
--------------------------------------------------------------------
"""

import json
from pathlib import Path

MORDOR_FILE = "knowledge_base/mordor_validation_set.json"
EVENTS_PER_DATASET = 3


def main() -> None:
    p = Path(MORDOR_FILE)
    if not p.exists():
        print(f"[!] KHONG TIM THAY {MORDOR_FILE}")
        return

    with open(p, encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        print("[!] Cau truc khong phai list nhu ban dump truoc cho thay.")
        return

    for i, item in enumerate(data, 1):
        print("#" * 78)
        print(f"# DATASET {i}/{len(data)} - {item.get('query_name', '?')} "
              f"(Technique {item.get('technique_id', '?')})")
        print(f"# Tong so su kien trong dataset: {item.get('num_events_total', '?')}")
        print("#" * 78)

        events = item.get("sample_events") or []
        if not events:
            print("  (khong co sample_events)")
            print()
            continue

        all_keys = set()
        for ev in events:
            if isinstance(ev, dict):
                all_keys.update(ev.keys())
        print(f"  TAT CA CAC TRUONG XUAT HIEN ({len(all_keys)}): {sorted(all_keys)}")
        print()

        for j, ev in enumerate(events[:EVENTS_PER_DATASET], 1):
            print(f"  --- Su kien mau #{j} ---")
            print(json.dumps(ev, ensure_ascii=False, indent=2, default=str))
            print()
        print()


if __name__ == "__main__":
    main()
