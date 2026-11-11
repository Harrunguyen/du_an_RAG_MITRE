# -*- coding: utf-8 -*-
"""
35_apply_step2_pool30.py
--------------------------------------------------------------------
GD5 - BUOC 2: tang RERANK_POOL_SIZE tu 15 len 30 trong
13_grounded_prompting.py (TOP_TECHNIQUES giu nguyen = 8 nen do dai
prompt khong doi).

Co so: phep do Buoc 1 (34_measure_retrieval_presence.py) cho thay
T1071.001 xep hang 17/64 trong Tactic -> nam NGOAI pool 15 o 12/12 phien
(Rerank khong the cuu). Voi pool 30: co mat trong pool 12/12, vao top-8
sau rerank o 10/12 phien.

Chi sua DUNG 1 hang so. Co marker, sao luu, --revert, kiem tra anchor.

Cach chay (trong C:\\Du an\\project):
    python 35_apply_step2_pool30.py
    python 35_apply_step2_pool30.py --revert
--------------------------------------------------------------------
"""

import shutil
import sys
from pathlib import Path

TARGET = Path("13_grounded_prompting.py")
BACKUP = Path("13_grounded_prompting.py.bak_step2")
MARKER = "# PATCH_GD5_STEP2_POOL30_APPLIED"

OLD = "RERANK_POOL_SIZE = 15"
NEW = "RERANK_POOL_SIZE = 30"


def fail(msg):
    print(f"[!] {msg}")
    sys.exit(1)


def main():
    if "--revert" in sys.argv:
        if not BACKUP.exists():
            fail("Khong tim thay file sao luu .bak_step2 (chua tung chay patch nay).")
        shutil.copy(BACKUP, TARGET)
        print("[+] Da khoi phuc 13_grounded_prompting.py ve truoc Buoc 2 (pool = 15).")
        return

    if not TARGET.exists():
        fail(f"Khong tim thay {TARGET} trong thu muc hien tai.")

    src = TARGET.read_text(encoding="utf-8")

    if MARKER in src:
        print("[!] Da chay patch nay truoc do (tim thay marker). Muon chay lai: --revert truoc.")
        return

    n = src.count(OLD)
    if n != 1:
        fail(f"Tim thay {n} lan {OLD!r} (can dung 1). Chua ghi gi. "
             "Hay gui lai dong khai bao RERANK_POOL_SIZE trong 13_grounded_prompting.py.")

    shutil.copy(TARGET, BACKUP)
    print(f"[+] Da sao luu -> {BACKUP}")
    TARGET.write_text(f"{MARKER}\n" + src.replace(OLD, NEW, 1), encoding="utf-8")

    print("[+] Da ap dung Buoc 2: RERANK_POOL_SIZE 15 -> 30 (TOP_TECHNIQUES van = 8)")
    print("\n[+] Buoc tiep theo: chay lai danh gia 72 phien nhu cac lan truoc:")
    print("      python 14_run_baseline_comparison.py")
    print("    Tieu chi khong thoai lui (cau hinh C): F1 >= 0.923, FN = 0, FP <= 2.")
    print("    Hay dan toan bo output (ke ca bang Technique Accuracy chinh xac / theo ho)")
    print("    va, neu co, danh sach _retrieved_techniques cua 12 phien tan cong.")


if __name__ == "__main__":
    main()
