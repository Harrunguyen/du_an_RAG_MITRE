# -*- coding: utf-8 -*-
"""
27_extract_mordor_samples.py
--------------------------------------------------------------------
CHI DOC, KHONG SUA GI CA.

In ra cau truc va vai dong mau cua moi dataset trong
knowledge_base/mordor_validation_set.json, de tu do viet 5 vi du
log tu nhien (Data-to-Text) cho giao dien demo Streamlit, dung dinh
dang dong nhat voi pipeline BOTS v2 hien co.

Cach chay:
    python 27_extract_mordor_samples.py
--------------------------------------------------------------------
"""

import json
from pathlib import Path

MORDOR_FILE = "knowledge_base/mordor_validation_set.json"
MAX_SAMPLE_ROWS = 5
MAX_FIELD_CHARS = 200


def main() -> None:
    p = Path(MORDOR_FILE)
    if not p.exists():
        print(f"[!] KHONG TIM THAY {MORDOR_FILE}")
        return

    with open(p, encoding="utf-8") as f:
        data = json.load(f)

    print(f"[*] Kieu du lieu goc: {type(data).__name__}")

    # Ho tro ca 2 kha nang cau truc: list cac dataset, hoac dict {technique: [...]}
    if isinstance(data, dict):
        items = []
        for key, val in data.items():
            if isinstance(val, list):
                for entry in val:
                    entry = dict(entry) if isinstance(entry, dict) else {"data": entry}
                    entry.setdefault("technique_id", key)
                    items.append(entry)
            elif isinstance(val, dict):
                val = dict(val)
                val.setdefault("technique_id", key)
                items.append(val)
    elif isinstance(data, list):
        items = data
    else:
        print("[!] Cau truc JSON khong nhu du kien.")
        return

    print(f"[+] Tong so dataset/entry o cap cao nhat: {len(items)}\n")

    for i, item in enumerate(items, 1):
        print("=" * 70)
        print(f"DATASET #{i}")
        print("=" * 70)
        if not isinstance(item, dict):
            print(repr(item)[:500])
            continue

        for k, v in item.items():
            if k == "rows" or k == "data" or k == "records":
                continue
            v_str = str(v)
            if len(v_str) > MAX_FIELD_CHARS:
                v_str = v_str[:MAX_FIELD_CHARS] + "..."
            print(f"  {k}: {v_str}")

        rows = item.get("rows") or item.get("data") or item.get("records")
        if isinstance(rows, list) and rows:
            print(f"  -> So dong du lieu: {len(rows)}")
            print(f"  -> {min(MAX_SAMPLE_ROWS, len(rows))} dong mau dau tien:")
            for j, row in enumerate(rows[:MAX_SAMPLE_ROWS], 1):
                row_str = json.dumps(row, ensure_ascii=False, default=str)
                if len(row_str) > 500:
                    row_str = row_str[:500] + "..."
                print(f"     [{j}] {row_str}")
        print()


if __name__ == "__main__":
    main()
