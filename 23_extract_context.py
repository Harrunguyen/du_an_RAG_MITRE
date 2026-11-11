# -*- coding: utf-8 -*-
"""
23_extract_context.py
--------------------------------------------------------------------
CHI DOC, KHONG SUA GI CA.

In ra cac doan code can thiet de toi viet chinh xac ban va Bien phap 3
(bat Flashrank reranker trong pipeline chinh 13_grounded_prompting.py),
dua tren cach 17_measure_topk_retrieval_accuracy.py da lam (da chay
thanh cong truoc do).

Cach chay:
    python 23_extract_context.py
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


def print_lines(lines, start, end, label=""):
    for j in range(start, end):
        if 0 <= j < len(lines):
            print(j + 1, lines[j])
    if label:
        print(label)


def main() -> None:
    c17 = read("17_measure_topk_retrieval_accuracy.py")
    if c17:
        lines17 = c17.splitlines()
        print("===== 17: 40 DONG DAU (import + Ranker init) =====")
        print_lines(lines17, 0, min(40, len(lines17)))
        print()
        print("===== 17: QUANH cac dong hierarchical_retrieve / Ranker / rerank =====")
        seen = set()
        for i, l in enumerate(lines17):
            if "hierarchical_retrieve" in l or "Ranker(" in l or "rerank" in l.lower():
                s, e = max(0, i - 4), min(len(lines17), i + 5)
                key = (s, e)
                if key in seen:
                    continue
                seen.add(key)
                print_lines(lines17, s, e, "...")
        print()

    c12 = read("12_hybrid_retrieval.py")
    if c12:
        print("===== 12_hybrid_retrieval.py: def hierarchical_retrieve(...) =====")
        m = re.search(r"def hierarchical_retrieve.*?(?=\ndef |\Z)", c12, re.S)
        print(m.group(0) if m else "NOT_FOUND")
        print()
        print("===== 12_hybrid_retrieval.py: def rerank_candidates(...) =====")
        m2 = re.search(r"def rerank_candidates.*?(?=\ndef |\Z)", c12, re.S)
        print(m2.group(0) if m2 else "NOT_FOUND")
        print()
        print("===== 12_hybrid_retrieval.py: 25 DONG DAU (import Ranker/flashrank) =====")
        print_lines(c12.splitlines(), 0, min(25, len(c12.splitlines())))


if __name__ == "__main__":
    main()
