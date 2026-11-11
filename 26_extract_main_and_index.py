# -*- coding: utf-8 -*-
"""
26_extract_main_and_index.py
--------------------------------------------------------------------
CHI DOC, KHONG SUA GI CA.

In ra khoi 'if __name__ == "__main__":' cua 13_grounded_prompting.py
(de biet cach nap cac collection ChromaDB) va dinh nghia class
CollectionIndex trong 12_hybrid_retrieval.py (de biet constructor),
phuc vu viet giao dien demo Streamlit tai su dung dung logic hien co.

Cach chay:
    python 26_extract_main_and_index.py
--------------------------------------------------------------------
"""

import re
from pathlib import Path


def read(path: str) -> str:
    p = Path(path)
    if not p.exists():
        print(f"[!] KHONG TIM THAY {path}")
        return ""
    return p.read_text(encoding="utf-8")


def main() -> None:
    c13 = read("13_grounded_prompting.py")
    if c13:
        print("===== 13_grounded_prompting.py: khoi if __name__ == '__main__': =====")
        m = re.search(r'if __name__ == ["\']__main__["\']:.*\Z', c13, re.S)
        print(m.group(0) if m else "NOT_FOUND")
        print()
        print("===== 13_grounded_prompting.py: cac dong chua 'get_collection' =====")
        for i, l in enumerate(c13.splitlines(), 1):
            if "get_collection" in l or "PersistentClient" in l or "CollectionIndex(" in l:
                print(i, l)
        print()

    c12 = read("12_hybrid_retrieval.py")
    if c12:
        print("===== 12_hybrid_retrieval.py: class CollectionIndex =====")
        m2 = re.search(r"class CollectionIndex.*?(?=\nclass |\ndef [a-zA-Z_]+\(|\Z)", c12, re.S)
        print(m2.group(0) if m2 else "NOT_FOUND")
        print()
        print("===== 12_hybrid_retrieval.py: cac dong chua 'get_collection' =====")
        for i, l in enumerate(c12.splitlines(), 1):
            if "get_collection" in l or "PersistentClient" in l:
                print(i, l)
        print()

    c17 = read("17_measure_topk_retrieval_accuracy.py")
    if c17:
        print("===== 17_measure_topk_retrieval_accuracy.py: cac dong nap collection =====")
        for i, l in enumerate(c17.splitlines(), 1):
            if "get_collection" in l or "PersistentClient" in l or "CollectionIndex(" in l:
                print(i, l)


if __name__ == "__main__":
    main()
