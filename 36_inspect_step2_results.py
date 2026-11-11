# -*- coding: utf-8 -*-
"""
36_inspect_step2_results.py
--------------------------------------------------------------------
GD5 - Buoc 2b: CHI DOC, khong sua gi, khong goi LLM.
Muc dich: tra loi 2 cau hoi sau lan chay pool=30 (C: TP11 FP2 TN58 FN1):
  (1) 1 phien FN va 2 phien FP la phien nao, he thong tra gi, vi sao
      bi tinh la FN (Triage chan hay LLM tra "None"/loi)?
  (2) Voi 12 phien tan cong, _retrieved_techniques co chua T1071.001 khong,
      LLM chon gi?
Dong thoi in cau truc file ket qua va thanh phan danh gia cua
14_run_baseline_comparison.py de toi doi chieu cach tinh TP/FP.

Cach chay (trong C:\\Du an\\project):
  1) copy knowledge_base\\baseline_comparison_results.json knowledge_base\\baseline_comparison_results_pool30.json
  2) python 36_inspect_step2_results.py > step2_inspect.txt
  3) gui file step2_inspect.txt (hoac dan noi dung) vao chat.
--------------------------------------------------------------------
"""

import json
import re
import sys
from pathlib import Path

CANDIDATES = [
    "knowledge_base/baseline_comparison_results_pool30.json",
    "knowledge_base/baseline_comparison_results.json",
]


def short(v, n=220):
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return s if len(s) <= n else s[:n] + "...(cat)"


def walk_lists(obj, path="$"):
    """Tim moi list-of-dict trong JSON."""
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        yield path, obj
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk_lists(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:3]):
            yield from walk_lists(v, f"{path}[{i}]")


def main():
    f = next((Path(p) for p in CANDIDATES if Path(p).exists()), None)
    if f is None:
        print("[!] Khong thay file ket qua.")
        return
    print(f"[i] Doc file: {f}\n")
    data = json.loads(f.read_text(encoding="utf-8"))

    print("=" * 70)
    print("CAU TRUC FILE")
    print("=" * 70)
    if isinstance(data, dict):
        for k, v in data.items():
            print(f"- {k}: {type(v).__name__}"
                  + (f" (len={len(v)})" if hasattr(v, '__len__') else ""))
    found = list(walk_lists(data))
    for path, lst in found:
        print(f"\n[list] {path}  n={len(lst)}  keys={list(lst[0].keys())}")

    # Tim danh sach ban ghi cua cau hinh C (full pipeline)
    cand = [(p, l) for p, l in found
            if re.search(r"(^|[._])(c|full|hier|pipeline)", p.lower()) and len(l) >= 60]
    if not cand:
        cand = [(p, l) for p, l in found if len(l) >= 60]
    print("\n[i] Ung vien danh sach ban ghi C:", [(p, len(l)) for p, l in cand])

    for path, lst in cand:
        print("\n" + "=" * 70)
        print(f"BAN GHI CHI TIET: {path}")
        print("=" * 70)
        print("Ban ghi dau tien (day du):")
        print(short(lst[0], 1500))
        # In cac phien: tat ca ban ghi co nhan tan cong + moi ban ghi la FP/FN
        for i, r in enumerate(lst):
            text = json.dumps(r, ensure_ascii=False).lower()
            gt = ""
            for k in r:
                if re.search(r"ground|gt|label|expected|true", k.lower()):
                    gt = str(r[k])
            is_attack = "t1071" in gt.lower() or "t1071" in text[:400]
            pred_keys = [k for k in r if re.search(r"pred|result|output|response|analysis", k.lower())]
            flag = ""
            for k in r:
                if re.search(r"outcome|verdict|cm|confusion|status|type|category|detect", k.lower()):
                    flag += f" {k}={short(r[k], 40)}"
            line = f"#{i:>2} GT={gt[:30]!s:<30}{flag}"
            show = is_attack or re.search(r"\bfp\b|\bfn\b|false", text)
            if show:
                print(line)
                for k in pred_keys:
                    print(f"     {k}: {short(r[k], 600)}")
                for k in r:
                    if "retriev" in k.lower():
                        print(f"     {k}: {short(r[k], 300)}")

    # Thanh phan danh gia trong 14_run_baseline_comparison.py
    p14 = Path("14_run_baseline_comparison.py")
    if p14.exists():
        src = p14.read_text(encoding="utf-8")
        print("\n" + "=" * 70)
        print("14_run_baseline_comparison.py - cac ham va doan tinh TP/FP/FN")
        print("=" * 70)
        print("Ham:", re.findall(r"^def (\w+)\(", src, re.M))
        for m in re.finditer(r"^def (\w*(?:metric|evaluat|score|classif|detect)\w*)\(.*?(?=^def |\Z)",
                             src, re.M | re.S):
            print("\n--- " + m.group(1) + " ---")
            print(m.group(0)[:3500])
    else:
        print("\n[!] Khong thay 14_run_baseline_comparison.py trong thu muc hien tai.")


if __name__ == "__main__":
    sys.exit(main())
