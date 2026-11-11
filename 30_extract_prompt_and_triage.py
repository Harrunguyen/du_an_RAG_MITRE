# -*- coding: utf-8 -*-
"""
30_extract_prompt_and_triage.py
--------------------------------------------------------------------
CHI DOC, KHONG SUA GI CA.

In ra toan bo source code cua cac ham lien quan toi Triage Gate va
Grounded Prompting (system prompt gui cho LLM) trong
13_grounded_prompting.py, de xac dinh chinh xac:
  1. Cho nao la prompt goc (de them chi thi "chi tra loi bang tieng
     Anh/Viet") tranh doan LLM tra loi bang tieng Trung.
  2. Logic/nguong cua Triage Gate (de xem co the noi long de bat
     duoc cac ca bi bo lot khong, ma khong lam tang False Positive
     tren tap 72 phien Ground Truth da co).

Cach chay:
    python 30_extract_prompt_and_triage.py > prompt_and_triage_dump.txt
--------------------------------------------------------------------
"""

import re
from pathlib import Path

TARGET_FILE = "13_grounded_prompting.py"


def extract_function(src: str, func_name: str) -> str:
    """Trich xuat toan bo source cua 1 ham top-level (bat dau bang 'def <func_name>(' o cot 0)."""
    pattern = re.compile(rf"^def {re.escape(func_name)}\(.*", re.MULTILINE)
    m = pattern.search(src)
    if not m:
        return f"[!] KHONG TIM THAY ham '{func_name}'"
    start = m.start()
    # Tim diem bat dau cua ham/class top-level tiep theo sau start
    next_def = re.compile(r"^(def |class )", re.MULTILINE)
    m2 = next_def.search(src, m.end())
    end = m2.start() if m2 else len(src)
    return src[start:end].rstrip()


def find_lines_with(src: str, keyword: str, context: int = 2) -> str:
    lines = src.splitlines()
    out = []
    for i, line in enumerate(lines):
        if keyword.lower() in line.lower():
            lo = max(0, i - context)
            hi = min(len(lines), i + context + 1)
            out.append(f"  [dong {i+1}]")
            out.extend(f"    {lines[j]}" for j in range(lo, hi))
            out.append("")
    return "\n".join(out) if out else f"  (khong tim thay '{keyword}')"


def main() -> None:
    p = Path(TARGET_FILE)
    if not p.exists():
        print(f"[!] KHONG TIM THAY {TARGET_FILE}")
        return
    src = p.read_text(encoding="utf-8")

    print("#" * 78)
    print("# 1) Cac dong co chua 'triage' (khong phan biet hoa/thuong)")
    print("#" * 78)
    print(find_lines_with(src, "triage", context=3))

    print("#" * 78)
    print("# 2) Toan bo ham build_grounded_prompt (neu co)")
    print("#" * 78)
    print(extract_function(src, "build_grounded_prompt"))
    print()

    print("#" * 78)
    print("# 3) Toan bo ham analyze_log")
    print("#" * 78)
    print(extract_function(src, "analyze_log"))
    print()

    # Tim moi ham co ten chua 'triage' hoac 'benign' hoac 'gate'
    all_func_names = re.findall(r"^def (\w+)\(", src, re.MULTILINE)
    triage_like = [n for n in all_func_names if any(k in n.lower() for k in ("triage", "benign", "gate"))]
    if triage_like:
        print("#" * 78)
        print(f"# 4) Cac ham co ten lien quan Triage/Benign/Gate: {triage_like}")
        print("#" * 78)
        for name in triage_like:
            print(extract_function(src, name))
            print()
    else:
        print("#" * 78)
        print("# 4) Khong co ham nao ten chua 'triage'/'benign'/'gate' rieng biet")
        print("#" * 78)
        print("    (logic Triage Gate co the nam luon trong analyze_log() o muc 3 phia tren)")

    print()
    print("#" * 78)
    print(f"# 5) Danh sach TAT CA ham top-level trong {TARGET_FILE}: {all_func_names}")
    print("#" * 78)


if __name__ == "__main__":
    main()
