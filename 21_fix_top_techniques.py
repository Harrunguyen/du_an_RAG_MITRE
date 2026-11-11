# -*- coding: utf-8 -*-
"""
21_fix_top_techniques.py
--------------------------------------------------------------------
SUA LOI cua ban va 20 (Bien phap 1).

Ket qua chay thu cho thay: sau khi va, T1071.001 BIEN MAT khoi
danh sach "_retrieved_techniques" (chi con 12 ung vien, toan la
T1205/T1090/T1568 va cac bien the). Nguyen nhan: ban va 20 giam
TOP_TECHNIQUES tu 25 xuong 12 de "chong loang ngu canh", nhung theo
chan doan truoc do (script 18), T1071.001 xep hang ~21/64 trong
Tactic da loc -> bi cat dut hoan toan khi gioi han con 12.

=> Patch nay KHOI PHUC TOP_TECHNIQUES len 28 (co bien +7 so voi hang
   #21 de an toan), trong khi VAN GIU nguyen cac sua doi dung cua
   ban va 20 (num_ctx=8192, mo ta 400 ky tu/Technique).

   Uoc luong prompt: 28 ung vien x (60+400) ky tu + 4000 ky tu overhead
   = ~17,880 ky tu = ~5,100 token -> van nam duoi nguong num_ctx=8192.

Cach chay (trong C:\\Du an\\project, SAU KHI da chay 20_apply_improvement_1.py):
    python 21_fix_top_techniques.py
    python 21_fix_top_techniques.py --revert     (quay lai TOP_TECHNIQUES=12)
--------------------------------------------------------------------
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

TARGET = Path("13_grounded_prompting.py")
BACKUP2 = Path("13_grounded_prompting.py.bak2")
MARKER1 = "# PATCH_IMPROVEMENT_1_APPLIED"
MARKER2 = "# PATCH_FIX_TOPTECH_APPLIED"

NEW_TOP_TECHNIQUES = 28


def fail(msg: str) -> None:
    print(f"[!] {msg}")
    sys.exit(1)


def revert() -> None:
    if not BACKUP2.exists():
        fail("Khong tim thay 13_grounded_prompting.py.bak2 (chua tung chay patch nay).")
    shutil.copy(BACKUP2, TARGET)
    print("[+] Da khoi phuc TOP_TECHNIQUES ve gia tri truoc patch nay (12).")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--revert", action="store_true")
    args = parser.parse_args()

    if args.revert:
        revert()
        return

    if not TARGET.exists():
        fail(f"Khong tim thay {TARGET} trong thu muc hien tai.")

    src = TARGET.read_text(encoding="utf-8")

    if MARKER1 not in src:
        fail("File CHUA duoc va boi 20_apply_improvement_1.py. "
             "Hay chay 'python 20_apply_improvement_1.py' truoc.")

    if MARKER2 in src:
        print("[!] Da chay patch nay truoc do roi (tim thay marker).")
        print("    Neu muon chay lai: 'python 21_fix_top_techniques.py --revert' truoc.")
        return

    shutil.copy(TARGET, BACKUP2)
    print(f"[+] Da sao luu -> {BACKUP2}")

    new_src, n = re.subn(
        r"^TOP_TECHNIQUES\s*=\s*\d+",
        f"TOP_TECHNIQUES = {NEW_TOP_TECHNIQUES}",
        src,
        count=1,
        flags=re.MULTILINE,
    )
    if not n:
        fail("Khong tim thay dong 'TOP_TECHNIQUES = ...' de sua.")

    new_src = f"{MARKER2}\n" + new_src
    TARGET.write_text(new_src, encoding="utf-8")

    print(f"[+] Da doi TOP_TECHNIQUES -> {NEW_TOP_TECHNIQUES} (giu nguyen num_ctx=8192, mo ta 400 ky tu)")

    cand_chars = NEW_TOP_TECHNIQUES * (60 + 400)
    total_tokens = int((cand_chars + 4000) / 3.5)
    print(f"\n[*] Uoc luong prompt moi: ~{total_tokens:,} token (nguong num_ctx = 8,192) "
          f"=> {'OK, con du cho' if total_tokens < 8192 else 'CANH BAO: gan nguong'}")

    print("\n[+] Buoc tiep theo:")
    print("      python 13_grounded_prompting.py")
    print("    Kiem tra: 'T1071.001' co xuat hien trong _retrieved_techniques khong,")
    print("    va technique_id cuoi cung co doi sang T1071/T1071.001 khong.")


if __name__ == "__main__":
    main()
